/**
 * IntraCapital Watchtower - Client-Side Real-Time Activity Tracking Snippet
 */
(function (window) {
    'use strict';

    var WatchtowerTracker = {
        config: {
            endpoint: '/api/track',
            userId: null,
            autoTrackClicks: true,
            autoTrackForms: true,
            autoTrackNav: true,
            debug: false
        },

        sessionStartTime: Date.now(),
        failedActionCount: 0,
        clickTimes: [],

        init: function (options) {
            if (options) {
                for (var key in options) {
                    if (options.hasOwnProperty(key)) {
                        this.config[key] = options[key];
                    }
                }
            }

            // Get or create persistent User ID
            if (!this.config.userId) {
                var storedId = localStorage.getItem('wt_user_id');
                if (!storedId) {
                    storedId = 'usr_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now().toString(36);
                    localStorage.setItem('wt_user_id', storedId);
                }
                this.config.userId = storedId;
            }

            if (this.config.debug) {
                console.log('[Watchtower Tracker] Initialized for User ID:', this.config.userId);
            }

            if (this.config.autoTrackNav) {
                this.trackPageView();
            }

            if (this.config.autoTrackClicks) {
                this._setupClickTracking();
            }

            if (this.config.autoTrackForms) {
                this._setupFormTracking();
            }

            return this;
        },

        setUserId: function(id) {
            this.config.userId = id;
            localStorage.setItem('wt_user_id', id);
        },

        track: function (actionType, element, metadata) {
            var timeOnPage = Math.round((Date.now() - this.sessionStartTime) / 1000);
            
            var payload = {
                user_id: this.config.userId,
                action_type: actionType,
                element: element || window.location.pathname,
                timestamp: new Date().toISOString(),
                metadata: Object.assign({
                    url: window.location.href,
                    path: window.location.pathname,
                    referrer: document.referrer || 'direct',
                    screen: window.innerWidth + 'x' + window.innerHeight,
                    userAgent: navigator.userAgent,
                    timeOnPageSeconds: timeOnPage,
                    failed_attempts: this.failedActionCount
                }, metadata || {})
            };

            if (this.config.debug) {
                console.log('[Watchtower Tracker] Sending payload:', payload);
            }

            return fetch(this.config.endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(function (res) {
                return res.json();
            }).catch(function (err) {
                console.error('[Watchtower Tracker] Failed to transmit event:', err);
            });
        },

        trackPageView: function () {
            this.track('page_view', window.location.pathname, {
                title: document.title
            });
        },

        trackFailedAction: function (reason, details) {
            this.failedActionCount += 1;
            return this.track('failed_action', reason || 'authentication_or_form_error', {
                failed_attempts: this.failedActionCount,
                error_details: details || {}
            });
        },

        _setupClickTracking: function () {
            var self = this;
            document.addEventListener('click', function (e) {
                var target = e.target;
                if (!target) return;

                // Rate calculation for click-bot detection
                var now = Date.now();
                self.clickTimes.push(now);
                self.clickTimes = self.clickTimes.filter(function(t) { return now - t < 2000; });
                var rapidClickCount = self.clickTimes.length;

                var tag = target.tagName ? target.tagName.toLowerCase() : 'element';
                var text = (target.innerText || target.value || target.alt || '').trim().substring(0, 30);
                var elemDesc = tag + (target.id ? '#' + target.id : '') + (target.className ? '.' + target.className.replace(/\s+/g, '.') : '');
                
                if (text) elemDesc += ' ["' + text + '"]';

                // Track interactive elements
                if (['a', 'button', 'input', 'select', 'form'].indexOf(tag) !== -1 || target.getAttribute('role') === 'button' || rapidClickCount > 4) {
                    self.track('click', elemDesc, {
                        rapid_click_count: rapidClickCount,
                        click_rate_per_sec: rapidClickCount / 2.0
                    });
                }
            }, true);
        },

        _setupFormTracking: function () {
            var self = this;
            document.addEventListener('submit', function (e) {
                var form = e.target;
                if (!form) return;

                var formId = form.id || form.name || 'unnamed_form';
                var inputs = form.querySelectorAll('input, select, textarea');
                var formDataSummary = {};

                inputs.forEach(function (inp) {
                    if (inp.name && inp.type !== 'password') {
                        formDataSummary[inp.name] = inp.value ? inp.value.substring(0, 100) : '';
                    } else if (inp.type === 'password') {
                        formDataSummary[inp.name || 'password'] = '[PROTECTED]';
                    }
                });

                self.track('form_submit', 'Form#' + formId, {
                    form_id: formId,
                    fields_submitted: Object.keys(formDataSummary),
                    payload_sample: formDataSummary
                });
            }, true);
        }
    };

    window.WatchtowerTracker = WatchtowerTracker;

    // Auto-init on load if data attribute present
    document.addEventListener('DOMContentLoaded', function () {
        WatchtowerTracker.init();
    });

})(window);

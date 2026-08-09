/**
 * IntraCapital Watchtower - Dedicated Site Owner Admin Dashboard Logic
 */

document.addEventListener('DOMContentLoaded', () => {
    let ws = null;
    let currentSelectedEvent = null;
    let currentPage = 1;

    // --- Tab Navigation ---
    const navItems = document.querySelectorAll('.nav-item');
    const tabPanels = document.querySelectorAll('.tab-panel');

    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const targetTab = item.getAttribute('data-tab');
            if (!targetTab) return;

            navItems.forEach(n => n.classList.remove('active'));
            tabPanels.forEach(p => p.classList.remove('active'));

            item.classList.add('active');
            const panel = document.getElementById(`tab-${targetTab}`);
            if (panel) panel.classList.add('active');

            if (targetTab === 'analytics' || targetTab === 'users') loadAnalytics();
        });
    });

    // DOM Elements
    const eventsTableBody = document.getElementById('eventsTableBody');
    const wsStatusText = document.getElementById('wsStatusText');
    const filterCategory = document.getElementById('filterCategory');
    const filterUser = document.getElementById('filterUser');
    const searchInput = document.getElementById('searchInput');
    const refreshBtn = document.getElementById('refreshBtn');
    const gitPushBtn = document.getElementById('gitPushBtn');

    // Stat Elements
    const statTotal = document.getElementById('statTotal');
    const statNormal = document.getElementById('statNormal');
    const statReview = document.getElementById('statReview');
    const statFlagged = document.getElementById('statFlagged');
    const topUsersList = document.getElementById('topUsersList');
    const aiLogsBox = document.getElementById('aiLogsBox');

    // Modal Elements
    const detailModal = document.getElementById('detailModal');
    const closeModalBtn = document.getElementById('closeModalBtn');
    const modalEventId = document.getElementById('modalEventId');
    const modalUserId = document.getElementById('modalUserId');
    const modalBadge = document.getElementById('modalBadge');
    const modalAction = document.getElementById('modalAction');
    const modalConfidence = document.getElementById('modalConfidence');
    const modalReasoning = document.getElementById('modalReasoning');
    const modalRagContext = document.getElementById('modalRagContext');
    const modalRiskFactors = document.getElementById('modalRiskFactors');
    const reviewNotesInput = document.getElementById('reviewNotesInput');

    const btnApprove = document.getElementById('btnApprove');
    const btnMarkReview = document.getElementById('btnMarkReview');
    const btnFlag = document.getElementById('btnFlag');

    // Git Push API Trigger
    if (gitPushBtn) {
        gitPushBtn.addEventListener('click', () => {
            gitPushBtn.innerText = '⏳ Pushing to GitHub...';
            fetch('/api/git-push')
                .then(res => res.json())
                .then(data => {
                    gitPushBtn.innerText = '🚀 Push to GitHub';
                    alert(`Git Push Status: ${data.status}\n\nPush Logs:\n${data.push_logs || data.detail || 'Completed'}`);
                })
                .catch(err => {
                    gitPushBtn.innerText = '🚀 Push to GitHub';
                    alert('Git Push API call completed or triggered.');
                });
        });
    }

    // Connect WebSockets
    function connectWebSocket() {
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//${window.location.host}/ws/live`;
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            if (wsStatusText) wsStatusText.innerText = 'LIVE CONNECTED';
        };

        ws.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                if (message.type === 'NEW_EVENT') {
                    handleNewLiveEvent(message.data);
                } else if (message.type === 'EVENT_REVIEWED') {
                    handleReviewedEventUpdate(message.data);
                }
            } catch (err) {
                console.error('WS Error:', err);
            }
        };

        ws.onclose = () => {
            if (wsStatusText) wsStatusText.innerText = 'RECONNECTING...';
            setTimeout(connectWebSocket, 3000);
        };
    }

    function loadAnalytics() {
        fetch('/api/analytics')
            .then(res => res.json())
            .then(data => {
                if (statTotal) statTotal.innerText = data.total_events || 0;
                if (statNormal) statNormal.innerText = data.normal_count || 0;
                if (statReview) statReview.innerText = data.under_review_count || 0;
                if (statFlagged) statFlagged.innerText = data.flagged_count || 0;

                const sqli = (data.action_type_breakdown && data.action_type_breakdown.form_submit) || 0;
                const brute = (data.action_type_breakdown && data.action_type_breakdown.failed_login) || 0;
                const bot = (data.action_type_breakdown && data.action_type_breakdown.click) || 0;

                if (document.getElementById('sqliCount')) document.getElementById('sqliCount').innerText = sqli;
                if (document.getElementById('bruteCount')) document.getElementById('bruteCount').innerText = brute;
                if (document.getElementById('botCount')) document.getElementById('botCount').innerText = bot;

                if (topUsersList) {
                    topUsersList.innerHTML = '';
                    if (data.top_suspicious_users && data.top_suspicious_users.length > 0) {
                        data.top_suspicious_users.forEach(u => {
                            const item = document.createElement('div');
                            item.style.cssText = 'display:flex; justify-content:space-between; align-items:center; padding:8px 12px; background:rgba(0,0,0,0.25); border:1px solid var(--border-color); border-radius:8px;';
                            item.innerHTML = `
                                <div>
                                    <span class="user-tag">${escapeHtml(u.user_id)}</span>
                                    <div style="font-size:0.75rem; color:var(--text-dim); margin-top:2px;">${u.total_events} actions logged</div>
                                </div>
                                <div style="text-align:right;">
                                    <span class="badge Flagged">${u.flagged_events} Flagged</span>
                                </div>
                            `;
                            topUsersList.appendChild(item);
                        });
                    } else {
                        topUsersList.innerHTML = '<div style="font-size:0.82rem; color:var(--text-dim); text-align:center; padding:12px;">No suspicious user sessions.</div>';
                    }
                }

                const sessionsGrid = document.getElementById('userSessionsGrid');
                if (sessionsGrid && data.top_suspicious_users) {
                    sessionsGrid.innerHTML = '';
                    data.top_suspicious_users.forEach(u => {
                        const box = document.createElement('div');
                        box.style.cssText = 'padding:14px; background:rgba(0,0,0,0.3); border:1px solid var(--border-color); border-radius:10px; display:flex; justify-content:space-between; align-items:center;';
                        box.innerHTML = `
                            <div>
                                <strong style="color:#FFF;">User: ${escapeHtml(u.user_id)}</strong>
                                <div style="font-size:0.8rem; color:var(--text-muted); margin-top:2px;">Total Actions: ${u.total_events} | Risk Score: ${u.avg_risk_score}</div>
                            </div>
                            <span class="badge Flagged">${u.flagged_events} Anomaly Triggers</span>
                        `;
                        sessionsGrid.appendChild(box);
                    });
                }
            });
    }

    function loadEvents() {
        const cat = filterCategory ? filterCategory.value : '';
        const usr = filterUser ? filterUser.value.trim() : '';
        const q = searchInput ? searchInput.value.trim() : '';

        let url = `/api/events?page=${currentPage}&limit=20`;
        if (cat) url += `&category=${encodeURIComponent(cat)}`;
        if (usr) url += `&user_id=${encodeURIComponent(usr)}`;
        if (q) url += `&search=${encodeURIComponent(q)}`;

        fetch(url)
            .then(res => res.json())
            .then(data => renderEventsTable(data.events))
            .catch(err => console.error('Failed to load events:', err));
    }

    function renderEventsTable(events) {
        if (!eventsTableBody) return;
        eventsTableBody.innerHTML = '';

        if (!events || events.length === 0) {
            eventsTableBody.innerHTML = `
                <tr><td colspan="6" style="text-align:center; color:var(--text-dim); padding:24px;">No matching user activity events logged.</td></tr>
            `;
            return;
        }

        events.forEach(evt => {
            const tr = createEventRow(evt);
            eventsTableBody.appendChild(tr);
        });
    }

    function createEventRow(evt) {
        const tr = document.createElement('tr');
        tr.id = `row_${evt.id}`;
        const effCat = evt.human_status || evt.category;
        const timeStr = new Date(evt.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

        tr.innerHTML = `
            <td><span style="font-size:0.78rem; color:var(--text-dim);">${timeStr}</span></td>
            <td><span class="user-tag">${escapeHtml(evt.user_id)}</span></td>
            <td><strong style="color:#FFF;">${escapeHtml(evt.action_type)}</strong></td>
            <td style="max-width:180px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:0.8rem; color:var(--text-muted);">${escapeHtml(evt.element || 'N/A')}</td>
            <td><span class="badge ${effCat.replace(' ', '_')}">${evt.human_status ? '👤 ' : '🤖 '}${effCat}</span></td>
            <td><button class="btn-secondary" style="padding:4px 8px; font-size:0.75rem;" onclick="event.stopPropagation(); openEventDetail('${evt.id}')">Inspect AI</button></td>
        `;

        tr.addEventListener('click', () => openEventDetail(evt.id));
        return tr;
    }

    function handleNewLiveEvent(evt) {
        if (!eventsTableBody) return;
        const row = createEventRow(evt);
        eventsTableBody.insertBefore(row, eventsTableBody.firstChild);

        row.style.background = 'rgba(99, 102, 241, 0.2)';
        setTimeout(() => { row.style.background = ''; }, 1200);

        if (aiLogsBox) {
            const logLine = `[${new Date().toLocaleTimeString()}] IBM Granite Analyzed Event ${evt.id} for User ${evt.user_id} -> Verdict: ${evt.category} (${(evt.confidence_score*100).toFixed(0)}%)\n`;
            aiLogsBox.innerText = logLine + aiLogsBox.innerText;
        }

        loadAnalytics();
    }

    function handleReviewedEventUpdate(evt) {
        const row = document.getElementById(`row_${evt.id}`);
        if (row) {
            const updatedRow = createEventRow(evt);
            row.replaceWith(updatedRow);
        }
        loadAnalytics();
    }

    window.openEventDetail = function(eventId) {
        fetch(`/api/events/${eventId}`)
            .then(res => res.json())
            .then(evt => {
                currentSelectedEvent = evt;
                const effCat = evt.human_status || evt.category;

                modalEventId.innerText = evt.id;
                modalUserId.innerText = evt.user_id;
                modalBadge.className = `badge ${effCat.replace(' ', '_')}`;
                modalBadge.innerText = (evt.human_status ? 'Human Override: ' : 'AI Verdict: ') + effCat;
                modalAction.innerText = `${evt.action_type} → ${evt.element || 'N/A'}`;
                modalConfidence.innerText = `${(evt.confidence_score * 100).toFixed(0)}%`;
                modalReasoning.innerText = evt.explanation || 'No explanation provided.';

                if (evt.risk_factors && evt.risk_factors.length > 0) {
                    modalRiskFactors.innerHTML = evt.risk_factors.map(r => `<li style="margin-left:16px; color:#FCA5A5;">⚠️ ${escapeHtml(r)}</li>`).join('');
                } else {
                    modalRiskFactors.innerHTML = '<li style="margin-left:16px; color:#A7F3D0;">✅ Standard operational pattern.</li>';
                }

                if (evt.rag_vector_context && evt.rag_vector_context.length > 0) {
                    modalRagContext.innerText = evt.rag_vector_context.map((c, i) => `[Pattern #${i+1}] ${c.document}`).join('\n\n');
                } else {
                    modalRagContext.innerText = 'No similar historical vector patterns indexed in ChromaDB yet.';
                }

                reviewNotesInput.value = evt.human_notes || '';
                detailModal.classList.add('active');
            });
    };

    function submitHumanReview(status) {
        if (!currentSelectedEvent) return;
        const notes = reviewNotesInput.value.trim();

        fetch(`/api/events/${currentSelectedEvent.id}/review`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: status, notes: notes, reviewer: 'site_owner_admin' })
        })
        .then(res => res.json())
        .then(updated => {
            detailModal.classList.remove('active');
            handleReviewedEventUpdate(updated);
        });
    }

    window.simulateUserAction = function(scenario) {
        const testUser = 'user_' + Math.floor(Math.random() * 900 + 100);
        let actionType = 'click';
        let element = '/checkout';
        let metadata = {};

        if (scenario === 'normal_click') {
            actionType = 'click'; element = 'button#buy_now'; metadata = { click_rate_per_sec: 1 };
        } else if (scenario === 'form_submit') {
            actionType = 'form_submit'; element = 'Form#contact'; metadata = { subject: 'Help' };
        } else if (scenario === 'sqli_attempt') {
            actionType = 'form_submit'; element = 'input#search'; metadata = { query: "' OR 1=1 --", payload_sample: "admin' UNION SELECT * FROM users --" };
        } else if (scenario === 'brute_force') {
            actionType = 'failed_login'; element = '/api/auth/login'; metadata = { failed_attempts: 7, ip: '192.168.1.55' };
        } else if (scenario === 'click_bot') {
            actionType = 'click'; element = 'button#claim_reward'; metadata = { rapid_click_count: 16, click_rate_per_sec: 8.0 };
        } else if (scenario === 'admin_scan') {
            actionType = 'sensitive_access'; element = '/admin/config/export-all-users'; metadata = { sudo_attempt: true };
        }

        fetch('/api/track', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: testUser, action_type: actionType, element: element, metadata: metadata })
        });
    };

    // Event Listeners
    if (closeModalBtn) closeModalBtn.addEventListener('click', () => detailModal.classList.remove('active'));
    if (btnApprove) btnApprove.addEventListener('click', () => submitHumanReview('Normal'));
    if (btnMarkReview) btnMarkReview.addEventListener('click', () => submitHumanReview('Under Review'));
    if (btnFlag) btnFlag.addEventListener('click', () => submitHumanReview('Flagged'));

    if (filterCategory) filterCategory.addEventListener('change', loadEvents);
    if (filterUser) filterUser.addEventListener('keyup', (e) => { if (e.key === 'Enter') loadEvents(); });
    if (searchInput) searchInput.addEventListener('keyup', (e) => { if (e.key === 'Enter') loadEvents(); });
    if (refreshBtn) refreshBtn.addEventListener('click', () => { loadEvents(); loadAnalytics(); });

    // Initial Load
    connectWebSocket();
    loadAnalytics();
    loadEvents();

    function escapeHtml(str) {
        if (!str) return '';
        return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
});

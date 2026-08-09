# INTRACAPITAL — Real-Time User Activity & Threat Surveillance System

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![WebSockets](https://img.shields.io/badge/Realtime-WebSockets-6366F1.svg)](https://fastapi.tiangolo.com/advanced/websockets/)
[![ChromaDB](https://img.shields.io/badge/VectorDB-ChromaDB-FF6F00.svg)](https://www.trychroma.com/)
[![IBM Granite](https://img.shields.io/badge/AI Engine-IBM Granite 4.x-054ADA.svg)](https://www.ibm.com/granite)
[![LangGraph](https://img.shields.io/badge/Agent-LangGraph-8B5CF6.svg)](https://python.langchain.com/docs/langgraph/)

**INTRACAPITAL** is a full-stack real-time user-activity monitoring and threat detection system designed for site owners and enterprise administrators. It captures live actions (clicks, form submissions, page views, logins, sensitive endpoint scans), processes them through an **IBM Granite RAG AI pipeline via LangGraph and ChromaDB**, streams live updates over **FastAPI WebSockets**, and provides an explainable admin surveillance dashboard with **Human-in-the-Loop** overrides.

---

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.11+, FastAPI, Uvicorn |
| **Realtime Streaming** | FastAPI WebSockets (`/ws/live`) |
| **AI Reasoning Engine** | IBM Granite 4.x via local Ollama (`http://localhost:11434`) |
| **Log Parsing & Data Prep** | IBM Data Prep Kit + Docling (`LogParserKit`) |
| **Embeddings & Vector Store** | `sentence-transformers` (`all-MiniLM-L6-v2`) + ChromaDB |
| **Agent Orchestration** | LangGraph StateGraph state machine |
| **Database & Config** | SQLite (`watchtower.db`) + `python-dotenv` |
| **Frontend** | Vanilla HTML5, CSS3 (Glassmorphic dark UI), ES6 JavaScript |

---

## 🚀 System Architecture & Flow

```
[ Client Website ] ──(tracker.js)──> [ POST /api/track ]
                                           │
                                           ▼
                            [ LangGraph Classification Agent ]
                                           │
                ┌──────────────────────────┼──────────────────────────┐
                ▼                          ▼                          ▼
      [ Context Enrichment ]     [ Threat Inspection ]     [ IBM Granite Reasoning ]
   (ChromaDB Vector Retrieval)    (SQLi, XSS, Brute-Force)    (Ollama RAG Diagnosis)
                └──────────────────────────┬──────────────────────────┘
                                           │
                                           ▼
                           [ Save SQLite & ChromaDB Vector ]
                                           │
                                           ▼
                       [ Broadcast WebSocket Stream /ws/live ]
                                           │
                                           ▼
                         [ INTRACAPITAL Admin Dashboard ]
```

---

## ✨ Key Features

1. **Client-Side Embed Tracking Snippet (`tracker.js`)**:
   - Embeddable JS snippet capturing user clicks, input payloads, page navigation, time-on-page, click velocity, and authentication error counters.

2. **Real-Time Live Event Stream**:
   - WebSocket ticker table displaying live activity feed color-coded by AI category:
     - 🟢 **`Normal`**: Standard operational patterns.
     - 🟡 **`Under Review`**: Velocity anomalies or sensitive endpoint access.
     - 🔴 **`Flagged Threat`**: Critical threat vectors (SQL Injections, Brute-Force Logins, Click-Bots).

3. **Explainable AI Reasoning (RAG Grounded)**:
   - Every AI verdict provides clear, non-black-box natural-language explanations, risk indicators, and ChromaDB vector similarity context.

4. **Human-in-the-Loop Overrides**:
   - Administrators can review any event in the detail modal and override the AI verdict (**Mark Approved**, **Under Review**, or **Flag & Block**).
   - Human feedback is re-indexed into ChromaDB vector memory for active continuous learning.

5. **Interactive Anomaly Simulator**:
   - 1-click test launcher directly in the admin UI to test SQL Injections (`' OR 1=1 --`), Brute Force Logins, Click-Bot rates, and Admin Endpoint probes.

6. **Target Store Demo Page**:
   - Built-in e-commerce store demo (`http://localhost:8000/demo`) with embedded tracking script for live end-to-end testing.

---

## ⚡ Quick Start & Setup Guide

### 1. Clone & Navigate to Repository
```bash
git clone https://github.com/arshiyasheoran2006-creator/IntraCapital.git
cd IntraCapital
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. (Optional) Run IBM Granite via Ollama
Ensure local Ollama is running IBM Granite:
```bash
ollama run granite3.1-dense:8b
```
*(Note: If Ollama is offline or loading, INTRACAPITAL's vector-heuristic RAG fallback engine automatically takes over without service disruption).*

### 4. Launch Application Server
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Or:
```bash
python main.py
```

---

## 🌐 Application URLs

- **INTRACAPITAL Admin Dashboard**: [http://localhost:8000](http://localhost:8000)
- **Target Website Store Demo**: [http://localhost:8000/demo](http://localhost:8000/demo)
- **Client Embed Tracker Snippet**: `http://localhost:8000/tracker.js`

---

## 🔌 API Reference

### 1. Track User Event
- **`POST /api/track`**
- **Payload**:
  ```json
  {
    "user_id": "usr_9921a",
    "action_type": "form_submit",
    "element": "input#search_query",
    "metadata": {
      "query": "' OR 1=1 --",
      "failed_attempts": 0
    }
  }
  ```

### 2. List Paginated Events
- **`GET /api/events?page=1&limit=20&category=Flagged`**

### 3. Inspect Single Event Detail + RAG Context
- **`GET /api/events/{event_id}`**

### 4. Human-in-the-Loop Review Override
- **`POST /api/events/{event_id}/review`**
- **Payload**:
  ```json
  {
    "status": "Flagged",
    "notes": "Verified SQL injection attempt in search bar",
    "reviewer": "admin_john"
  }
  ```

### 5. Summary Analytics
- **`GET /api/analytics`**

---

## 💻 Client-Side Website Embed Instructions

To track user activity on your external website, embed this snippet before your `</body>` tag:

```html
<script src="http://localhost:8000/tracker.js" data-auto-init="true"></script>
```

### Custom Event API:
```javascript
// Track custom business actions:
WatchtowerTracker.track('purchase', 'button#checkout', { amount: 129.99 });

// Track failed password/auth actions:
WatchtowerTracker.trackFailedAction('invalid_login', { attempt: 3 });
```

---

## 📄 License

MIT License. Designed & Developed for INTRACAPITAL Enterprise Intelligence.

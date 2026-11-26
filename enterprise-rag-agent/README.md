# 🚀 Enterprise AI Solutions & RAG Agent
### Forward Deployed Engineering (FDE) • RAG + Tool-Calling Architecture

An end-to-end Enterprise AI Solutions Agent built to bridge unstructured company knowledge (SOPs, return policies, warranty documentation) with structured operational ERP data (orders, logistics tracking, automated ticket dispatch).

Designed specifically to showcase the core responsibilities of a **Forward Deployed Engineer (FDE) / AI Solutions Engineer**: ingesting client data, engineering agentic tool workflows, connecting backend databases, and building transparent, auditable AI systems.

---

## 🌟 Key Architecture & Capabilities

```
                  ┌───────────────────────────────┐
                  │    Enterprise Chat Console    │
                  │ (Live Trace & Citation View)  │
                  └──────────────┬────────────────┘
                                 │
                     POST /api/chat (FastAPI)
                                 │
                                 ▼
                 ┌────────────────────────────────┐
                 │     Enterprise FDE Agent       │
                 │   - Intent & Entity Parser     │
                 │   - Multi-Step Orchestrator    │
                 └──────┬──────────┬──────────┬───┘
                        │          │          │
        ┌───────────────┘          │          └────────────────┐
        ▼                          ▼                           ▼
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────────┐
│  RAG Engine     │       │ ERP Tools (SQL) │       │ Support Action Tool │
│ - Markdown SOPs │       │ - Order Lookup  │       │ - Ticket Escalation │
│ - TF-IDF Vector │       │ - Return Window │       │ - Priority Routing  │
│ - Cosine Sim    │       │ - Tracking Info │       │ - Status Logging    │
└─────────────────┘       └─────────────────┘       └─────────────────────┘
```

1. **Semantic RAG Ingestion & Hybrid Retrieval (`app/rag_engine.py`)**:
   - Ingests unstructured markdown and text documentation from `app/data/knowledge_base/`.
   - Chunks documents by logical headers and builds normalized vector representations with stop-word filtering and TF-IDF weighting.
   - Computes cosine similarity retrieval with exact-match boost for sub-second grounded answers.

2. **Autonomous Tool Calling & Action Execution (`app/tools.py`)**:
   - `lookup_order(order_id)`: Queries live SQLite database for SKU, customer information, delivery timestamps, and courier AWB.
   - `check_return_eligibility(order_id)`: Combines operational delivery dates with category-specific return windows (e.g., 7 days for high-value laptops, 15 days for audio).
   - `create_support_ticket(...)`: Writes escalated tickets to the database with UUID generation and priority tags.
   - `search_knowledge_base(query)`: Semantic retrieval from policy documents.

3. **Transparent Execution Trace Inspector**:
   - Every user message generates a step-by-step audit trail showing which tool was executed, what arguments were passed, what data came back, and which knowledge chunks were cited.

4. **Zero-Failure Local Deployment**:
   - Runs out of the box with zero paid API dependencies, utilizing an intelligent local reasoning and retrieval engine with optional LLM API fallback.

---

## 🛠️ Tech Stack

- **Backend Framework:** FastAPI 0.115 (Python 3.13)
- **Validation & Serialization:** Pydantic v2
- **Database:** SQLite (`enterprise_data.db`)
- **RAG & Search:** Vector / Cosine Similarity Index
- **Frontend Dashboard:** Vanilla JavaScript, HTML5, Modern Dark CSS (Zero build step, instant load)

---

## ⚡ Quick Start

### 1. Launch with One Click (Windows)
Simply double-click **`run.bat`** in this folder. It will launch the FastAPI server and open your browser automatically at:
```
http://127.0.0.1:8000
```

### 2. Manual Startup via Terminal
```bash
# Navigate to the project root
cd coding/enterprise-rag-agent

# Run with your Python environment
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

---

## 💡 Sample Test Scenarios for Demos & Interviews

1. **Return Window & Refund Policy Check:**
   > *"Can I return order ORD-98214? Also how long do refunds take?"*
   * **What happens:** The agent queries `orders` for `ORD-98214`, evaluates delivery date vs. policy, and retrieves the refund SLA (2-4 days for UPI).

2. **Logistics & Carrier Tracking:**
   > *"Where is order ORD-98215 and which courier is carrying it?"*
   * **What happens:** Agent executes `lookup_order`, detects `OUT_FOR_DELIVERY` status, and surfaces the BlueDart/Delhivery AWB number.

3. **Policy Inquiry (Pure RAG):**
   > *"What is the warranty coverage for the LuminaBook Laptop?"*
   * **What happens:** Semantic search locates the product warranty SOP and answers with the 2-Year On-Site + ADP coverage details.

4. **Action Dispatch (Ticket Creation):**
   > *"My smartwatch ORD-98216 stopped working. Please escalate and raise an urgent ticket."*
   * **What happens:** Agent parses the issue, creates a `TKT-XXXXXX` record in the database, tags priority as `HIGH`, and displays the confirmation.

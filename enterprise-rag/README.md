# 🏢 Enterprise RAG Intelligence System
### HackerEarth Enterprise RAG Challenge Submission

A secure, context-aware Retrieval-Augmented Generation (RAG) system with strict Role-Based Access Control (RBAC) across heterogeneous enterprise data silos.

---

## 🎯 Challenge Requirements Coverage

| Requirement | Implementation |
|---|---|
| Multi-format data (PDF, CSV, JSON) | `.txt` docs, `.csv` financials & employees, `.json` audit logs & alerts |
| Semantic/hybrid search | ChromaDB + `all-MiniLM-L6-v2` sentence embeddings |
| Cross-source context retrieval | Multi-collection ChromaDB with per-query routing |
| Strict RBAC enforcement | JWT auth + role-gated collection access + content redaction |
| Grounded responses | Mistral LLM with context-only system prompt |
| Source attribution | Every answer includes citations with filename, type, relevance score |
| Minimal hallucination | Temperature 0.1, strict context-only prompt, confidence scoring |
| Explainability | Intent classification, chunk count, confidence badge, source excerpts |

---

## 🏗️ Architecture

```
User → Login (JWT) → Query API
                        ↓
               RBAC Permission Check
                        ↓
               Query Intent Router
                (HR / Finance / IT / Compliance / General)
                        ↓
               ChromaDB Semantic Retrieval
               (filtered by allowed collections)
                        ↓
               Content Redaction Filter
               (salary/PII/credentials stripped per role)
                        ↓
               Mistral LLM Generator
               (context-only, low temperature)
                        ↓
               Cited Response + Confidence Score
```

---

## 📁 Project Structure

```
enterprise-rag/
├── data/
│   ├── pdfs/
│   │   ├── hr_policy_handbook.txt       # HR policies, salary bands, benefits
│   │   ├── compliance_policy.txt        # GDPR, SOX, data retention
│   │   ├── it_infrastructure_report_q1_2024.txt  # IT report, incidents
│   │   └── company_faq.txt              # Public FAQ
│   ├── csv/
│   │   ├── employees.csv                # 50 employee records
│   │   └── department_financials.csv    # 2024 quarterly budgets
│   ├── json/
│   │   ├── audit_logs.json              # 15 security/system events
│   │   └── system_alerts.json           # 12 infrastructure alerts
│   └── access_policies.json             # RBAC config & user-role mappings
├── backend/
│   ├── main.py        # FastAPI app (login, query endpoints)
│   ├── rbac.py        # JWT auth, role permissions, content filtering
│   ├── ingest.py      # ChromaDB ingestion pipeline
│   ├── retriever.py   # Semantic search + confidence scoring
│   ├── router.py      # Query intent classification
│   └── generator.py   # Mistral RAG generation
├── frontend/
│   ├── index.html     # UI shell
│   ├── style.css      # Dark enterprise theme
│   └── app.js         # Login, chat, source panel
├── requirements.txt
├── setup.sh           # One-command setup
└── run.sh             # Start backend
```

---

## 🚀 Quick Start

### 1. Clone and setup
```bash
cd enterprise-rag
export MISTRAL_API_KEY=your_mistral_key_here
bash setup.sh
```

`setup.sh` requires Python 3.10+ and will prefer `python3.10` when it is installed.

### 2. Run the backend
```bash
bash run.sh
# API running at http://localhost:8000
# Swagger docs at http://localhost:8000/docs
```

### 3. Open the frontend
```
Open frontend/index.html in your browser
```

---

## 👥 Demo Users & RBAC

| User | Role | Access |
|---|---|---|
| `alice_admin` | Admin | All data including credentials, salary, security |
| `tom_hr` | HR Manager | HR docs, employee records, compliance, salary |
| `fiona_finance` | Finance Analyst | Financial CSVs, compliance docs |
| `ivan_it` | IT Support | Audit logs, alerts, IT infrastructure reports |
| `eve_employee` | Employee | Public FAQ only |

### RBAC Demo Scenarios

**Salary query as `eve_employee`:**
> "What are the salary bands?" → ⛔ Blocked — salary info restricted to HR/Admin

**Security incident query as `fiona_finance`:**
> "Were there any breaches?" → No access to `it_logs` collection, no results

**Same query as `alice_admin`:**
> Full incident details from audit logs with citations

---

## 🔒 Security Features

- **JWT Authentication** — All queries require valid bearer tokens
- **Collection-level RBAC** — Collections gated by minimum role
- **Content Redaction** — Salary figures, credentials, PII stripped from responses based on role
- **Query Sensitivity Check** — Sensitive keyword detection blocks queries before retrieval
- **Zero knowledge leakage** — LLM instructed to answer only from provided context

---

## 📊 Dataset Summary

| File | Records | Type | Role Required |
|---|---|---|---|
| `hr_policy_handbook.txt` | ~400 lines | Policy Doc | hr_manager |
| `compliance_policy.txt` | ~350 lines | Compliance | hr_manager |
| `it_infrastructure_report_q1_2024.txt` | ~300 lines | Tech Report | it_support |
| `company_faq.txt` | ~20 Q&As | FAQ | employee |
| `employees.csv` | 50 records | Structured | hr_manager |
| `department_financials.csv` | 28 records | Financial | finance_analyst |
| `audit_logs.json` | 15 events | JSON Logs | it_support |
| `system_alerts.json` | 12 alerts | JSON Logs | it_support |

---

## 🧠 Key Design Decisions

1. **ChromaDB over Pinecone/Weaviate** — Local, zero-config, production-capable
2. **`all-MiniLM-L6-v2`** — Fast, lightweight, strong semantic performance
3. **Collection-per-domain** — RBAC maps cleanly to ChromaDB collections
4. **Temperature 0.1** — Minimizes hallucination for factual enterprise data
5. **Content redaction layer** — Adds defense-in-depth even if retrieval returns sensitive chunks

---

## 📡 API Reference

```
POST /login       { "username": "alice_admin", "role": "admin" }
                  → { "token": "...", "role": "admin", ... }

POST /query       { "question": "...", "token": "..." }
                  → { "answer": "...", "sources": [...], "confidence": "high", ... }

GET  /health      → { "status": "ok" }
GET  /roles       → list of demo users
GET  /docs        → Swagger UI
```

# System architecture and implementation

ProjectMate | Md Ariful Islam | Asia Pacific University | December 2026

## Scope and requirements

ProjectMate is a local research prototype for project knowledge support and task management. Its four functional requirements are evidence-based project Q&A, budget and deadline risk analysis, controlled purchase recording, and scheduled email reporting. The system uses fictional projects rather than live accounting records. Non-functional goals include traceability, predictable financial calculations, project isolation, responsive interaction and safe failure when information is missing.

## Component architecture

```mermaid
flowchart TD
 U[Browser] --> W[FastAPI and session handling]
 W --> E[Orchestration engine]
 W --> H[SQLite history]
 E --> R[PDF search and direct extraction]
 R --> P[Project PDFs]
 R --> L[Fine-tuned LLM via llama.cpp]
 E --> L
 E --> B[Python calculations and validation]
 B --> X[Active Excel test workbook]
 B --> A[Backups and audit records]
 S[Independent scheduler] --> X
 S --> N[Notification history and delivery state]
 S --> M[SMTP email and weekly reports]
```

The browser submits natural language and explicit actions. FastAPI checks the project and actor, maintains session authorization and dispatches requests. The orchestration engine prioritises deterministic routes for known budget, deadline and metadata questions; other language tasks may call the model. Retrieval supplies relevant PDF evidence rather than relying on model memory alone. The model is not permitted to write directly to Excel. Python validates and executes approved operations. The scheduler is a separate process and does not require the model server.

## Implementation map

| Module | Responsibility |
|---|---|
| pm_web.py | HTTP endpoints, session state, authorization, streaming and dashboard |
| pm_engine.py | Intent routing, conversational context, purchase drafts and response construction |
| pm_history.py | SQLite conversation persistence |
| ask_pdf.py | Model requests, evidence-based answer generation, cancellation |
| search_pdfs.py / fast_documents.py | PDF retrieval and direct extraction for recognised document sections |
| inference_config.py | Local inference configuration and explicitly authorised remote endpoint selection |
| check_risks.py | Decimal-based budget calculations and task classification |
| record_purchase.py / edit_excel.py | Validation, preview, controlled workbook modification |
| reconcile_audit.py | Audit reconciliation after manual restoration |
| notifications.py | New, changed and resolved risk events |
| scheduler.py / weekly_report.py / email_service.py | Scheduled monitoring, report creation and SMTP delivery |
| performance_log.py | Application latency and routing measurements |
| web/ | HTML, CSS and JavaScript interface |

## HTTP interface

| Method and path | Purpose |
|---|---|
| GET / | Serve interface and establish session cookie |
| GET /api/projects | List available project metadata |
| POST /api/chat | Messages, login, logout, rename, delete, confirm and cancel actions |
| POST /api/stream | Stream message responses |
| POST /api/stop | Request cancellation of active generation |
| GET /api/dashboard/{project_id} | Authorized financial, task and audit data |
| GET /api/inference-status | Inference configuration status |

The chat request carries project, actor, chat, message, action, password and preview_id fields as applicable. Confirmation is separate from ordinary streaming. Authorization is scoped to session, project and actor. The shared manager password is not a production identity system. The app restricts Host and POST Origin to localhost on port 8512; it is not ready for direct public exposure.

## Data model

Each project has project.json, budget.xlsx and a docs directory. The metadata defines project ID, name, currency, timezone, owners and workbook. The web app creates budget_test_copy.xlsx on first chat and uses it for subsequent operations. SQLite stores chat history; authorization and pending previews are in memory. Audit JSONL records prepared and committed events; scheduler JSON tracks risk history and delivery progress. Baseline workbooks are reset sources, not the active purchase destination.

## Budget and deadline rules

Actual expenditure is the sum of Paid expense totals; commitments are the sum of Open order totals. Forecast = actual + commitments + remaining need. Headroom = approved budget minus forecast. If actual exceeds allocation, status is Over budget; otherwise a missing remaining need yields Insufficient data, a forecast exceeding allocation yields Forecast overrun, and other cases yield Within budget. An incomplete category prevents a complete overall forecast. Remaining needs must exclude costs already paid or committed. Category overruns must not be presented as an overall project overrun.

Incomplete tasks are overdue before today's date, due soon from today through six days ahead, upcoming thereafter, or No due date when missing. Completed, cancelled, canceled and done tasks are excluded. The implementation uses the server's local date unless a test date is supplied.

## Purchase transaction lifecycle

```mermaid
flowchart TD
 Q[Purchase request] --> D[Extract and merge draft]
 D --> V{Complete and valid?}
 V -->|No| F[Ask for missing or corrected fields]
 F --> D
 V -->|Yes| P[Preview with workbook hash and actor]
 P --> C{Explicit confirmation?}
 C -->|Cancel| N[Discard draft]
 C -->|Confirm| A[Recheck authorization and preview identity]
 A --> H[Lock and revalidate workbook]
 H --> B[Backup and prepared audit event]
 B --> W[Atomic replacement of test workbook]
 W --> L[Committed audit event]
```

Required fields: status (Paid or Open), date, category, description, quantity, unit_cost, approval_ref, supplier, planned; Paid additionally needs tx_id and Open needs po_ref. Python calculates total. Quantity must be a positive integer, price positive and total valid to two decimal places. Text resembling spreadsheet formulas is rejected. Duplicate transaction IDs and possible duplicate paid purchases are blocked. Linked orders require matching category and amount; partial payment is unsupported. StartLine purchases above BDT 50,000 are blocked because dual approval cannot be verified. The Malaysian project's RM 5,000 dual-approval rule is documented but not equivalently enforced by this code; do not demonstrate it as an implemented control. Workbook changes after preview invalidate confirmation. The append range is limited to row 1000.

## Monitoring lifecycle

Risk events are compared with previous state to avoid repeating unchanged conditions. Changed and resolved conditions are recorded. A delivery cursor tracks pending email events. Weekly reporting uses ISO calendar weeks. Windows scripts register a daily 9am task and store SMTP credentials with Windows DPAPI. The configured account and computer must be available. A crash between SMTP delivery and cursor update can produce duplicate delivery. No exactly-once guarantee is claimed.

## Deployment boundary

Current deployment: browser and FastAPI on localhost:8512, llama.cpp on localhost:8080, local persistent files. A separate Colab T4 experiment demonstrated GPU inference, not complete cloud hosting. Remote inference is optional: PROJECTMATE_REMOTE_URL must end in /v1 and use HTTPS or a loopback tunnel, PROJECTMATE_REMOTE_KEY is required, and PROJECTMATE_REMOTE_CONSENT=yes explicitly permits sending inference data. Connection failures and selected transient HTTP errors can fall back to local inference; authentication errors must not silently fall back. Public deployment requires HTTPS, real identity management, tenant authorization, persistent storage, secure secrets, backups, and a cloud scheduler. These are future work, not implemented production guarantees.

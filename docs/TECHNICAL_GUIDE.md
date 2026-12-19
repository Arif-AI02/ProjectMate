# Technical guide

## Architecture
Browser (web/index.html, style.css, app.js) -> FastAPI (pm_web.py) -> pm_engine.py. The engine uses deterministic routing, project metadata and conversation context, with local Qwen3.5-4B V2 inference via llama.cpp for language tasks. ask_pdf.py and search_pdfs.py retrieve PDF evidence and construct cited answers; fast_documents.py handles recognized synthetic document sections directly. SQLite (pm_history.py) stores chat history/context by session, project, actor and chat. Pending purchase previews and authorization are in memory, not restored after restart.

check_risks.py computes paid expenditure, open commitments and forecast = spent + committed + remaining need. Missing remaining needs prevent a complete forecast. Category overruns are not equivalent to overall project overrun. Task dates use the local date; completed/cancelled tasks are excluded. record_purchase.py validates required fields, duplicates, approval constraints, preview identity and workbook state. Writes target budget_test_copy.xlsx only, with backup, atomic replacement and prepared/committed audit events. The original budget.xlsx is protected. Forecast estimates are not automatically reduced by a planned purchase; remaining needs must be maintained to avoid double counting.

notifications.py detects new/changed/resolved risks and deduplicates state. scheduler.py manages delivery cursor and ISO-week report generation. email_service.py uses SMTP over TLS. Windows scheduled scripts support a daily 9am task for SL-001; weekly email is sent on the first successful run of a new ISO week. The task requires the configured Windows user and available machine. SMTP delivery is not exactly-once across a crash.

## Optional monitoring setup
Start a chat in the application to initialize test copies. To run without sending mail:

```powershell
python scheduler.py --workbook projects/SL-001/budget_test_copy.xlsx --state projects/SL-001/notification_history.json --project SL-001 --currency BDT --weekly
```
For email, set PM_SMTP_HOST, PM_SMTP_PORT, PM_SMTP_USER, PM_EMAIL_TO and PM_SMTP_PASSWORD in the current process; use a secure prompt for the password. Run save_email_credentials.ps1 then enable_scheduled_email.ps1 on the intended Windows account. Clear the plaintext process environment password afterwards. DPAPI configuration is stored under LOCALAPPDATA/ProjectMate. Do not share credentials. These scripts register or replace the existing task ProjectMate-SL001-Monitor, so do not run them from a fresh release folder if the existing task should remain attached to your working installation.

## Limitations and security
Local research prototype, not a production multi-user service. Shared manager password does not establish individual identity. Localhost and origin checks are not substitutes for production authentication, TLS, access control and session hardening. Do not expose either server to the public internet. Purchase approvals above the StartLine threshold are blocked when dual approval cannot be verified. Audit files are local and not tamper-proof. PDF retrieval and AI answers may be incomplete or wrong; check evidence. Formula expressions are preserved in tested transactions, not independently recalculated by Excel. Do not use live financial data without additional validation. No remote deployment without system owner permission.

## Maintenance checklist

Before publishing, inspect the repository for secrets, private documents, SQLite history, audit logs, backup workbooks and model binaries. Keep the sample data synthetic. Use a separate virtual environment. Preserve the baseline workbooks and worksheet headers. Verify model checksum after download. For changes to routing or purchase validation, run the regression suite before live testing. For changes to PDF documents, rerun evidence-based questions because retrieval and direct extraction may depend on existing section headings and filenames. Review university publication requirements and model licence terms before releasing code or weights.

See ARCHITECTURE.md for component boundaries, endpoints and transaction flow; AI_DEVELOPMENT.md for training and model evaluation methodology.

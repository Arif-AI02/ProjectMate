# User guide and demonstration checklist

1. Start the web launcher as described in README. Select StartLine (SL-001) and the manager identity Md Ariful Islam. Start a new chat.
2. Ask “Explain StartLine in detail” and inspect the charter/catalogue citations. Ask “What is our total approved budget?” (BDT 1,800,000). Ask “What about marketing?” (forecast BDT 428,000, overrun BDT 28,000). Ask about the overall forecast; Software & Platforms has missing remaining needs, so a complete forecast is unavailable.
3. Ask “Which tasks are overdue?” Results depend on today's date and workbook status. Ask for the office address; unsupported details should not be invented.
4. Rename the conversation, refresh and reopen it. Restart the web server and verify history persists in the same browser/session and project/actor. Authentication should not persist across a server restart.
5. Log in with the manager password. Open dashboard tabs for budget, tasks, purchases, commitments, risks and audit. Log out and verify the dashboard is restricted.
6. Log in again. Say “I bought 4 temperature sensors.” Provide Paid status, date, Equipment & Kits category, BDT 850 unit cost, supplier Demo Electronics, approval DEMO-001, and planned purchase when prompted. Inspect the BDT 3,400 preview. Correct quantity to 6 and inspect BDT 5,100. Cancel. No expense should be saved. Use only the test workbook for any confirmed demonstration.
7. Switch to PM-DEMO-001. Ask for total approved budget (RM 70,000) and laptop forecast (RM 56,000; RM 6,000 over). Verify project separation.
8. Optional: show existing scheduler logs and previously received email, rather than sending a new email during the presentation.

Check each step on the target browser. The release does not claim these final live checks have been performed. Document questions may take tens of seconds or longer on the Windows CPU; deterministic calculations are usually much faster. Use Stop if needed.

## Troubleshooting and demonstration preparation

Start inference first and verify http://127.0.0.1:8080/health before starting FastAPI. Open the interface at http://127.0.0.1:8512 rather than a public address. If the dashboard returns 403, select the correct project and actor and authenticate again. If a purchase preview expires after editing Excel, request a new preview. If a model response is slow, use Stop and demonstrate deterministic budget or deadline questions while checking model health. If a workbook is locked, close Excel before attempting an application write. If email does not arrive, inspect scheduler.log and delivery state; unchanged risks and an already-sent weekly report may legitimately produce no new email.

For the teacher, show the original workbook, the active test copy, a before/after budget calculation, a deadline change, a cancelled purchase, and an authorised confirmed purchase using fictional data. Show the appended row and audit record. Restore from a clean baseline only after archiving any evidence needed for assessment. Do not expose credentials or personal records in screenshots.

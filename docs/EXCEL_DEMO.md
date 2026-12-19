# Manual Excel demonstration

The supplied `budget.xlsx` files are standard, unprotected Excel workbooks. They retain their original worksheet names, column headers and formulas. All data is fictional.

1. Start ProjectMate and send a chat message for StartLine. The app creates `projects/SL-001/budget_test_copy.xlsx` from the baseline.
2. Open **budget_test_copy.xlsx** in Microsoft Excel. This is the active workbook used by the app. The original `budget.xlsx` remains a clean reset copy.
3. In Allocations, change the Approved budget for Marketing & Promotion from 400000 to 450000. Save and close Excel. Ask ProjectMate for the marketing budget status. The baseline forecast is 428000; headroom should now be 22000 instead of a 28000 forecast overrun.
4. In Tasks, choose an incomplete task and change its Due date to yesterday (use YYYY-MM-DD). Save and close. Ask for overdue tasks. Then change Status to Completed and ask again.
5. In Expenses, edit a Paid row's numeric total_cost to demonstrate actual spending changes. Keep quantity, unit_cost and total_cost consistent. In RemainingNeeds, change the remaining estimate to demonstrate forecast changes. Avoid counting the same planned expense twice.
6. To demonstrate a purchase, authenticate as a manager, provide the required fields and confirm the preview. Reopen the test workbook to see the new row.

## Worksheets

| Sheet | Manual use |
|---|---|
| Summary | Formula-based overview; do not overwrite formulas |
| Allocations | Approved budgets |
| Expenses | Actual purchases |
| Commitments | Open purchase orders |
| RemainingNeeds | Future spending estimates |
| Tasks | Owners, status and due dates |
| About | Workbook notes |

Keep headers and sheet names unchanged. Close Excel before confirming an AI purchase. Refresh the dashboard or ask again after saving manual edits. The app computes risk directly from input values, not cached Summary formulas.

To reset, stop the web app and archive the active test workbook and its audit/notification records outside the repository. Delete the active test copy only after preserving any desired records. Restart and send a message to recreate it. Do not overwrite a workbook while a purchase preview is pending.

For a local report without sending email:

```bash
python scheduler.py --workbook projects/SL-001/budget_test_copy.xlsx --state projects/SL-001/notification_history.json --project SL-001 --currency BDT --weekly
```

The fixed example task dates are from December 2026; adjust them relative to the demonstration date.

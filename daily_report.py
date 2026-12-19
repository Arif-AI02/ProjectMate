# Creates the daily project status report.
# Reads the latest workbook and prepares text for email.

"""Read-only daily report using the existing deterministic risk engine."""
from check_risks import report, rows
from openpyxl import load_workbook


def build(workbook, today, project, currency, events=()):
    # Read project facts and prepare the report text.
    facts = report(workbook, today)
    categories = facts['categories']
    tasks = facts['tasks']
    money = lambda v: f'{currency} {v:,.2f}' if v is not None else 'Unknown'
    budget = sum((r['budget'] for r in categories))
    spent = sum((r['spent'] for r in categories))
    committed = sum((r['committed'] for r in categories))
    missing = [r['category'] for r in categories if r['forecast'] is None]
    forecast = None if missing else sum((r['forecast'] for r in categories))
    lines = [f'{project} | Daily project report | {today}', '', 'FINANCIAL OVERVIEW', f'Approved budget: {money(budget)}', f'Actual expenditure: {money(spent)}', f'Open commitments: {money(committed)}', f'Unspent allocation: {money(budget - spent)}', f'Total forecast: {money(forecast)}', f'Overall forecast variance (forecast minus budget): {money(None if forecast is None else forecast - budget)}']
    if missing:
        lines.append('Missing remaining estimates: ' + ', '.join(missing))
    lines += ['', 'CATEGORY DETAILS']
    for r in categories:
        lines.append(f"{r['category']}: approved {money(r['budget'])}; spent {money(r['spent'])}; committed {money(r['committed'])}; forecast {money(r['forecast'])}; {r['status']}")
    b = load_workbook(workbook, read_only=True)
    try:
        all_tasks = rows(b, 'Tasks')
    finally:
        b.close()
    completed = sum((str(t['Status']).lower() in {'completed', 'done'} for t in all_tasks))
    lines += ['', f'TASK STATUS: {completed} completed; {len(tasks)} open']
    for risk in ('Overdue', 'Due soon', 'No due date', 'Upcoming'):
        lines += ['', risk.upper() + (' (today through next 6 days)' if risk == 'Due soon' else '')]
        selected = [t for t in tasks if t['risk'] == risk]
        lines.extend((f"{t['Task ID']} | {t['Task']} | Owner: {t['Owner'] or 'Missing'} | Due: {(str(t['Due date'])[:10] if t['Due date'] else 'Missing')}" for t in selected))
        if not selected:
            lines.append('None')
    lines += ['', 'NEW / CHANGED / RESOLVED RISK EVENTS']
    lines.extend((e.get('message', str(e)) for e in events))
    if not events:
        lines.append('No new risk events.')
    lines += ['', 'RECOMMENDED ACTIONS']
    actions = [f"Review {r['category']}: {r['status']}" for r in categories if r['status'] != 'Within budget']
    actions.extend((f"Follow up {t['Task ID']} with {t['Owner'] or 'unassigned owner'} ({t['risk']})" for t in tasks if t['risk'] in ('Overdue', 'Due soon', 'No due date')))
    lines.extend(actions or ['No immediate action identified.'])
    lines += ['', 'Source: latest saved ' + str(workbook.name if hasattr(workbook, 'name') else workbook), 'Forecast assumes remaining estimates exclude recorded expenses and commitments.', 'Monitoring completed.']
    return '\n'.join(lines) + '\n'

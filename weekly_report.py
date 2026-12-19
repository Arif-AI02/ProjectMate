# Creates a weekly project management report.
# Reads Excel and lists financial risks and open tasks.

"""Deterministic weekly management report."""
from check_risks import report


def build(workbook, today, project, currency):
    # Read project facts and prepare the report text.
    facts = report(workbook, today)
    lines = [f'{project} | Weekly management report | {today}', f'Currency: {currency}', '', 'BUDGET']
    for r in facts['categories']:
        forecast = 'Unknown' if r['forecast'] is None else f"{r['forecast']:,.2f}"
        lines.append(f"{r['category']}: approved {r['budget']:,.2f}; spent {r['spent']:,.2f}; committed {r['committed']:,.2f}; forecast {forecast}; {r['status']}. Source: {r['source']}")
    lines += ['', 'OPEN TASKS (including overdue and next seven calendar days)']
    for t in facts['tasks']:
        lines.append(f"{t['Task ID']} | {t['Task']} | {t['Owner']} | {(str(t['Due date'])[:10] if t['Due date'] else 'Missing date')} | {t['risk']} | Tasks row {t['_row']}")
    return '\n'.join(lines) + '\n'

# Tracks new, changed and resolved risks.
# Compares current workbook risks with saved history.

"""Local risk alerts. Run one check; scheduling and email are separate."""
import argparse
import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone, date
from check_risks import report, rows
from openpyxl import load_workbook


def collect(facts, include_inactive=False):
    # Create a dictionary of current budget and task risks.
    alerts = {}
    for r in facts['categories']:
        if not include_inactive and r['status'] == 'Within budget':
            continue
        key = 'budget:' + r['category']
        alerts[key] = dict(status=r['status'], category=r['category'], budget=str(r['budget']), spent=str(r['spent']), forecast=None if r['forecast'] is None else str(r['forecast']), source=r['source'])
    for t in facts['tasks']:
        if not include_inactive and t['risk'] not in {'Overdue', 'Due soon', 'No due date'}:
            continue
        key = 'task:' + str(t['Task ID'])
        alerts[key] = dict(status=t['risk'], task=str(t['Task']), due=str(t['Due date'])[:10] if t['Due date'] else None, owner=str(t['Owner']), source=f"Tasks row {t['_row']}")
    return alerts


def run(workbook, state, today=None):
    # Compare risks with history and save the updated state.
    state = Path(state)
    old = json.loads(state.read_text(encoding='utf-8')) if state.exists() else {'active': {}, 'events': []}
    facts = report(workbook, today)
    current = collect(facts)
    all_items = collect(facts, include_inactive=True)
    book = load_workbook(workbook, read_only=True)
    try:
        for t in rows(book, 'Tasks'):
            key = 'task:' + str(t['Task ID'])
            if key not in all_items:
                all_items[key] = dict(status=str(t['Status']), task=str(t['Task']), due=str(t['Due date'])[:10] if t['Due date'] else None, owner=str(t['Owner']), source=f"Tasks row {t['_row']}")
    finally:
        book.close()
    previous = old['active']
    events = [dict(event='changed' if k in previous else 'new', key=k, **v) for k, v in current.items() if previous.get(k) != v]
    events += [dict(event='resolved', key=k, **previous[k]) for k in sorted(previous.keys() - current.keys())]
    stamp = datetime.now(timezone.utc).isoformat()
    for event in events:
        key = event['key']
        before = previous.get(key, {})
        after = all_items.get(key, {})
        event['previous_status'] = before.get('status')
        event['current_status'] = after.get('status', 'Not found in workbook')
        event['status'] = event['current_status']
        if not after and event['event'] == 'resolved':
            # absence is not proof of resolution
            event['event'] = 'removed'
        event['previous'] = before or None
        event['current'] = after or None
        if key.startswith('budget:'):
            event['previous_forecast'] = before.get('forecast')
            event['current_forecast'] = after.get('forecast')
            event['forecast'] = after.get('forecast')
            category = next((r for r in facts['categories'] if r['category'] == event['category']), None)
            event['headroom'] = str(category['headroom']) if category and category['headroom'] is not None else None
        label = event.get('category', event.get('task', key))
        event['message'] = f"{label}: {event['previous_status'] or 'No previous alert'} -> {event['current_status']} ({event['event']})."
        if key.startswith('budget:'):
            event['message'] += f" Current forecast: {event['current_forecast']}; headroom: {event['headroom']}."
        event['recorded_at'] = stamp
        event['as_of'] = str(today or date.today())
    state.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=state.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'active': current, 'events': old['events'] + events}, f, indent=2)
        os.replace(name, state)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return events
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('workbook', type=Path)
    p.add_argument('--state', type=Path, required=True)
    p.add_argument('--as-of', type=date.fromisoformat)
    args = p.parse_args()
    events = run(args.workbook, args.state, args.as_of)
    for event in events:
        print(json.dumps(event, ensure_ascii=True))
    print(f'{len(events)} new, changed or resolved notifications.')

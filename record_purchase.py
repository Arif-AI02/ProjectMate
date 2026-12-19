# Records purchases safely in the test workbook.
# Checks details, confirmation and duplicates before saving.

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from datetime import date, datetime, timezone
from openpyxl import load_workbook
from check_risks import rows, num
from edit_excel import FIELDS


def normalized(value):
    # Clean text before comparing purchase details.
    return ' '.join(str(value or '').casefold().split())


def normalized_date(value):
    # Keep only the date part for comparisons.
    return str(value)[:10]


def possible_duplicate(row, draft, total):
    # Check whether a similar purchase already exists.
    if normalized_date(row['date']) != normalized_date(draft['date']):
        return False
    if normalized(row['category']) != normalized(draft['category']):
        return False
    if num(row['total_cost']) != total:
        return False
    same_description = normalized(row['description']) == normalized(draft['description'])
    same_supplier = bool(normalized(draft.get('supplier'))) and normalized(row['supplier']) == normalized(draft['supplier'])
    same_approval = bool(normalized(draft.get('approval_ref'))) and normalized(row['approval_ref']) == normalized(draft['approval_ref'])
    return same_description or (same_supplier and same_approval)


def digest(path):
    # Calculate a file fingerprint to detect workbook changes.
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def preview(path, draft, project, actor):
    # Validate the purchase and prepare a preview without writing to Excel.
    if actor not in project['owners']:
        raise PermissionError('Manager authorization required')
    d = dict(draft)
    required = ['status', 'date', 'category', 'description', 'quantity', 'unit_cost', 'approval_ref', 'supplier', 'planned']
    if d.get('status') == 'Paid':
        required.append('tx_id')
    elif d.get('status') == 'Open':
        required.append('po_ref')
    else:
        raise ValueError('Specify Paid or Open status')
    missing = [k for k in required if d.get(k) is None or d.get(k) == '']
    if missing:
        raise ValueError('Please provide: ' + ', '.join(missing))
    date.fromisoformat(d['date'])
    q = num(d['quantity'])
    price = num(d['unit_cost'])
    total = q * price
    if q <= 0 or q != q.to_integral_value() or price <= 0 or (total != total.quantize(num('0.01'))):
        raise ValueError('Invalid quantity or price')
    if type(d['planned']) is not bool:
        raise ValueError('Specify whether planned: true or false')
    if project['currency'] == 'BDT' and total > 50000:
        raise ValueError('Dual approval required above BDT 50,000; this prototype cannot verify dual approval, so saving is blocked.')
    for k in ('description', 'category', 'approval_ref', 'supplier', 'po_ref', 'tx_id'):
        v = d.get(k)
        if v is not None and (not isinstance(v, str) or v.lstrip().startswith(('=', '+', '-', '@'))):
            raise ValueError('Invalid text field: ' + k)
    before = digest(path)
    b = load_workbook(path)
    try:
        if d['category'] not in [r['Category'] for r in rows(b, 'Allocations')]:
            raise ValueError('Unknown budget category')
        expenses = rows(b, 'Expenses')
        orders = rows(b, 'Commitments')
        linked = None
        if d.get('tx_id') and any((r['tx_id'] == d['tx_id'] for r in expenses + orders)):
            raise ValueError('Duplicate transaction ID')
        if d.get('po_ref'):
            matches = [r for r in orders if r['po_ref'] == d['po_ref']]
            if matches:
                if len(matches) != 1 or d['status'] != 'Paid' or matches[0]['status'] != 'Open':
                    raise ValueError('Duplicate or closed order')
                r = matches[0]
                if r['category'] != d['category'] or num(r['total_cost']) != total:
                    raise ValueError('Linked order amount/category mismatch; partial payment unsupported')
                linked = r['_row']
        if d['status'] == 'Paid' and any((possible_duplicate(r, d, total) for r in expenses)):
            raise ValueError('Possible duplicate purchase; manual review required')
        sheet = 'Expenses' if d['status'] == 'Paid' else 'Commitments'
        row = b[sheet].max_row + 1
        if row > 1000:
            raise ValueError('Workbook formula range limit reached')
        d['quantity'] = int(q)
        d['unit_cost'] = float(price)
        d['total_cost'] = float(total)
        if digest(path) != before:
            raise ValueError('Workbook changed during preview')
        return {'draft': d, 'sheet': sheet, 'row': row, 'linked_row': linked, 'hash': before, 'actor': actor}
    finally:
        b.close()


def save(path, pending, project, actor, confirmed=False):
    # Save only a confirmed preview; keep a backup and audit trail.
    path = Path(path)
    if not confirmed or path.name != 'budget_test_copy.xlsx':
        raise PermissionError('Explicit confirmation and test workbook required')
    lock = path.with_suffix('.lock')
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)
    tmp = None
    try:
        if actor != pending['actor'] or digest(path) != pending['hash']:
            raise ValueError('Preview expired; create a new preview')
        fresh = preview(path, pending['draft'], project, actor)
        if fresh != pending:
            raise ValueError('Preview changed')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
        backup = path.with_name('backup_' + stamp + '.xlsx')
        shutil.copy2(path, backup)
        b = load_workbook(path)
        try:
            b[pending['sheet']].append([pending['draft'].get(k) for k in FIELDS])
            if pending['linked_row']:
                b['Commitments'].cell(pending['linked_row'], 1, 'Closed')
            fd, tmp = tempfile.mkstemp(suffix='.xlsx', dir=path.parent)
            os.close(fd)
            b.save(tmp)
        finally:
            b.close()
        audit = path.with_name('audit.jsonl')
        entry = {'time': stamp, 'actor': actor, 'backup': backup.name, 'purchase': pending, 'state': 'prepared'}
        with audit.open('a', encoding='utf8') as f:
            f.write(json.dumps(entry) + '\n')
        os.replace(tmp, path)
        tmp = None
        with audit.open('a', encoding='utf8') as f:
            f.write(json.dumps(dict(entry, state='committed')) + '\n')
        return f"Saved in test workbook: {pending['sheet']} row {pending['row']}."
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
        lock.unlink()

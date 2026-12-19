# Checks purchase history after workbook restoration.
# Compares audit entries with saved Excel records.

"""Record two previously performed SL-001 test restores, without editing Excel."""
import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from openpyxl import load_workbook
from check_risks import rows
TARGETS = {'TX-1b745b52dee94d298e086d0462b648b3': 'Duplicate robotics purchase removed by backup restoration', 'TX-e5f8a1a68b874740a09068373645e022': 'Incorrect Arduino unit price removed by backup restoration'}
KEEP = {'TX-2d941183cf1e4d948fa75c73a7156c60': 12500, 'TX-90c022f499f545c2a872e508cdd2f251': 4500}


def reconcile(folder, apply=False):
    # Compare purchase audit entries with the workbook.
    folder = Path(folder)
    path = folder / 'budget_test_copy.xlsx'
    audit = folder / 'audit.jsonl'
    lock = path.with_suffix('.lock')
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)
    try:
        original = audit.read_bytes()
        entries = [json.loads(l) for l in original.decode('utf-8').splitlines() if l.strip()]
        book = load_workbook(path, read_only=True)
        try:
            records = rows(book, 'Expenses') + rows(book, 'Commitments')
        finally:
            book.close()
        for tx, total in KEEP.items():
            matches = [r for r in records if r.get('tx_id') == tx]
            if len(matches) != 1 or matches[0]['total_cost'] != total:
                raise ValueError('Expected retained transaction missing or changed: ' + tx)
        additions = []
        for tx, reason in TARGETS.items():
            if any((r.get('tx_id') == tx for r in records)):
                raise ValueError('Transaction still present: ' + tx)
            matches = [e for e in entries if e.get('purchase', {}).get('draft', {}).get('tx_id') == tx]
            if any((e.get('state') == 'restored' for e in matches)):
                continue
            committed = [e for e in matches if e.get('state') == 'committed']
            if len(committed) != 1:
                raise ValueError('Expected one committed entry: ' + tx)
            e = committed[0]
            additions.append(dict(e, state='restored', recorded_at=datetime.now(timezone.utc).isoformat(), reason=reason, original_time=e['time'], actor='Local reconciliation operator'))
        for e in additions:
            print(e['reason'], e['purchase']['draft']['total_cost'])
        if apply and additions:
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
            shutil.copy2(audit, folder / f'audit_before_reconcile_{stamp}.jsonl')
            fd, tmp = tempfile.mkstemp(dir=folder)
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(original.rstrip(b'\r\n') + b'\n' + b''.join(((json.dumps(e) + '\n').encode() for e in additions)))
                os.replace(tmp, audit)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
        print(f'{len(additions)} restoration records ' + ('appended' if apply else 'proposed') + '; workbook unchanged.')
    finally:
        lock.unlink()
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--folder', default='projects/SL-001')
    p.add_argument('--apply', action='store_true')
    a = p.parse_args()
    reconcile(a.folder, a.apply)

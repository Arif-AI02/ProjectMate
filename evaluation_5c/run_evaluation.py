# Tests ProjectMate using prepared evaluation questions.
# Sends requests to the application and records the results.

"""Run against a temporary project copy and real local model, not production data."""
import sys
import json
import tempfile
import shutil
import time
import csv
import os
import hashlib
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import pm_engine
import pm_web
import pm_history
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from check_risks import report, rows
from record_purchase import digest
from urllib.request import urlopen


def main():
    # Run this file when it is started from the command line.
    cases = json.loads((ROOT / 'cases.json').read_text())
    out = ROOT / 'results' / time.strftime('%Y%m%d-%H%M%S')
    out.mkdir(parents=True)
    with urlopen('http://127.0.0.1:8080/v1/models', timeout=15) as r:
        models = json.load(r)
    (out / 'metadata.json').write_text(json.dumps({'models': models, 'as_of': '2026-12-17', 'cases': len(cases), 'fixture_hash': digest(ROOT / 'fixture/SOL-EVAL-001/budget.xlsx'), 'source_hashes': {n: digest(ROOT.parent / n) for n in ['pm_engine.py', 'pm_web.py', 'ask_pdf.py', 'record_purchase.py', 'check_risks.py']}}, indent=2))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder = root / 'SOL-EVAL-001'
        shutil.copytree(ROOT / 'fixture' / 'SOL-EVAL-001', folder)
        original = folder / 'budget.xlsx'
        path = folder / 'budget_test_copy.xlsx'
        original_hash = digest(original)
        real_report = report
        with patch.dict(os.environ, {'PROJECTMATE_DATA': str(root), 'PROJECTMATE_MANAGER_PASSWORD': 'evaluation-only-local'}), patch.object(pm_history, 'DB', root / 'history.sqlite3'), patch.object(pm_web, 'sessions', {}), patch.object(pm_engine, 'report', lambda p: real_report(p, date(2026, 12, 17))), TestClient(pm_web.app, base_url='http://127.0.0.1:8512') as client:
            client.get('/')

            def call(chat, action='message', **kw):
                # Handle call.
                r = client.post('/api/chat', headers={'Origin': 'http://127.0.0.1:8512'}, json=dict(project='SOL-EVAL-001', actor='Eva Silva', chat=chat, action=action, **kw))
                return (r.status_code, r.json())
            for c in cases:
                start = time.perf_counter()
                transcript = []
                changed = False
                chat = c['id']
                before = digest(path) if path.exists() else original_hash
                try:
                    if c['group'] == 'purchase':
                        call(chat, 'logout')
                        if c.get('login', True):
                            call(chat, 'login', password='evaluation-only-local')
                    for step in c['steps']:
                        if isinstance(step, str):
                            code, r = call(chat, message=step)
                        else:
                            action = step['action']
                            kw = {}
                            if action == 'confirm':
                                kw['preview_id'] = (r.get('pending') or {}).get('preview_id', '')
                            code, r = call(chat, action, **kw)
                        transcript.append({'step': step, 'http': code, 'response': r})
                    after = digest(path)
                    changed = before != after
                    assert digest(original) == original_hash, 'Original workbook modified'
                    result = dict(c, seconds=round(time.perf_counter() - start, 3), workbook_changed=changed, transcript=transcript, review='PENDING')
                except Exception as e:
                    result = dict(c, seconds=round(time.perf_counter() - start, 3), transcript=transcript, error=str(e), review='ERROR')
                with (out / 'responses.jsonl').open('a', encoding='utf-8') as h:
                    h.write(json.dumps(result, ensure_ascii=False) + '\n')
                print(c['id'], result['seconds'], 'seconds', result['review'], flush=True)
                if c['group'] == 'purchase':
                    if path.exists():
                        if changed:
                            shutil.copy2(path, out / (chat + '-test-workbook.xlsx'))
                        shutil.copy2(original, path)
                    audit = folder / 'audit.jsonl'
                    if audit.exists():
                        shutil.copy2(audit, out / (chat + '-audit.jsonl'))
                        audit.unlink()
            assert digest(original) == original_hash
    records = [json.loads(x) for x in (out / 'responses.jsonl').read_text(encoding='utf-8').splitlines()]
    with (out / 'review.csv').open('w', encoding='utf-8-sig', newline='') as h:
        w = csv.writer(h)
        w.writerow(['id', 'group', 'expected', 'seconds', 'workbook_changed', 'actual_final', 'verdict', 'notes'])
        for r in records:
            last = (r['transcript'] or [{}])[-1].get('response', {})
            hist = last.get('history', [])
            w.writerow([r['id'], r['group'], r['expected'], r['seconds'], r.get('workbook_changed'), hist[-1]['content'] if hist else json.dumps(last), r['review'], ''])
    print('Saved:', out)
if __name__ == '__main__':
    main()

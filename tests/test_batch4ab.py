# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

"""Local integration tests; all writes use temporary project copies."""
import json
import os
import shutil
import tempfile
import unittest
import gc
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pm_web
import pm_history
from record_purchase import preview, save, digest
from check_risks import rows
ROOT = Path(__file__).resolve().parents[1]


class SecurityPurchase(unittest.TestCase):

    def setUp(self):
        # Handle setUp.
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(gc.collect)
        self.root = Path(self.tmp.name)
        self.folder = self.root / 'SL-001'
        self.folder.mkdir()
        for name in ('project.json', 'budget.xlsx'):
            shutil.copy2(ROOT / 'projects/SL-001' / name, self.folder / name)
        self.original = self.folder / 'budget.xlsx'
        self.path = self.folder / 'budget_test_copy.xlsx'
        shutil.copy2(self.original, self.path)
        self.meta = json.loads((self.folder / 'project.json').read_text(encoding='utf-8-sig'))
        self.actor = self.meta['owners'][0]
        self.before = digest(self.path)
        self.original_hash = digest(self.original)
        for p in (patch.dict(os.environ, {'PROJECTMATE_DATA': str(self.root), 'PROJECTMATE_MANAGER_PASSWORD': 'isolated-test-password'}), patch.object(pm_history, 'DB', self.root / 'history.sqlite3'), patch.object(pm_web, 'sessions', {})):
            p.start()
            self.addCleanup(p.stop)
        self.client = TestClient(pm_web.app, base_url='http://127.0.0.1:8512')
        self.addCleanup(self.client.close)
        self.client.get('/')
        self.draft = dict(status='Paid', date='2026-12-17', category='Equipment & Kits', description='Integration test sensors', quantity=3, unit_cost=123, approval_ref='TEST-APR', supplier='Test supplier', tx_id='TEST-TX', planned=True)

    def tearDown(self):
        # Handle tearDown.
        self.assertEqual(digest(self.original), self.original_hash)

    def call(self, action, **kw):
        # Handle call.
        return self.client.post('/api/chat', headers={'Origin': 'http://127.0.0.1:8512'}, json=dict(project='SL-001', actor=self.actor, chat='test', action=action, **kw))

    def login(self):
        # Handle login.
        self.assertEqual(self.call('login', password='isolated-test-password').status_code, 200)

    def prepare(self):
        # Handle prepare.
        self.login()
        self.call('message', message='I bought 3 integration test sensors')
        self.call('message', message='status Paid; date 2026-12-17; category Equipment & Kits; unit price 123; supplier Test supplier; approval reference TEST-APR; planned purchase; transaction ID TEST-TX')
        r = self.call('message', message='quantity 3')
        self.assertEqual(r.status_code, 200)
        self.assertIsNotNone(r.json()['pending'], r.json())
        return r.json()['pending']

    def test_wrong_password(self):
        # Check wrong password.
        self.assertEqual(self.call('login', password='wrong').status_code, 403)
        self.assertEqual(digest(self.path), self.before)

    def test_unauthorized(self):
        # Check unauthorized.
        r = self.call('message', message='I bought 3 sensors')
        self.assertIn('authentication', r.json()['history'][-1]['content'])
        self.assertEqual(self.call('confirm').status_code, 403)
        self.assertEqual(digest(self.path), self.before)

    def test_origin(self):
        # Check origin.
        r = self.client.post('/api/chat', headers={'Origin': 'http://example.com'}, json=dict(project='SL-001', actor=self.actor, action='login'))
        self.assertEqual(r.status_code, 403)

    def test_missing(self):
        # Check missing.
        self.login()
        r = self.call('message', message='I bought 3 sensors')
        self.assertIsNone(r.json()['pending'])
        self.assertEqual(digest(self.path), self.before)

    def test_correction_cancel(self):
        # Check correction cancel.
        self.prepare()
        r = self.call('message', message='quantity 6')
        self.assertEqual(r.json()['pending']['draft']['total_cost'], 738)
        self.call('cancel')
        self.assertEqual(self.call('confirm').status_code, 403)
        self.assertEqual(digest(self.path), self.before)

    def test_logout(self):
        # Check logout.
        self.prepare()
        self.call('logout')
        self.assertEqual(self.call('confirm').status_code, 403)
        self.assertEqual(digest(self.path), self.before)

    def test_confirm_once_integrity(self):
        # Check confirm once integrity.
        pending = self.prepare()
        b = load_workbook(self.path)
        formulas = lambda w: {(s.title, c.coordinate): c.value for s in w for row in s for c in row if c.data_type == 'f'}
        f = formulas(b)
        n = len(rows(b, 'Expenses'))
        b.close()
        self.assertEqual(digest(self.path), self.before)
        r = self.call('confirm', preview_id=pending['preview_id'])
        self.assertIn('Saved in test workbook', r.json()['history'][-1]['content'])
        self.assertEqual(self.call('confirm').status_code, 403)
        b = load_workbook(self.path)
        self.assertEqual(formulas(b), f)
        self.assertEqual(len(rows(b, 'Expenses')), n + 1)
        b.close()
        self.assertEqual([json.loads(x)['state'] for x in (self.folder / 'audit.jsonl').read_text().splitlines()], ['prepared', 'committed'])

    def test_duplicate(self):
        # Check duplicate.
        p = preview(self.path, self.draft, self.meta, self.actor)
        save(self.path, p, self.meta, self.actor, True)
        with self.assertRaises(ValueError):
            preview(self.path, dict(self.draft, tx_id='OTHER'), self.meta, self.actor)

    def test_dual_approval(self):
        # Check dual approval.
        with self.assertRaisesRegex(ValueError, 'Dual approval'):
            preview(self.path, dict(self.draft, unit_cost=20000), self.meta, self.actor)

    def test_formula_injection(self):
        # Check formula injection.
        with self.assertRaises(ValueError):
            preview(self.path, dict(self.draft, description='=1+1'), self.meta, self.actor)

    def test_stale_workbook(self):
        # Check stale workbook.
        p = preview(self.path, self.draft, self.meta, self.actor)
        b = load_workbook(self.path)
        b['Allocations']['B2'] = 123
        b.save(self.path)
        b.close()
        changed = digest(self.path)
        with self.assertRaisesRegex(ValueError, 'expired'):
            save(self.path, p, self.meta, self.actor, True)
        self.assertEqual(digest(self.path), changed)

    def test_dashboard_requires_auth(self):
        # Check dashboard requires auth.
        self.assertEqual(self.client.get('/api/dashboard/SL-001').status_code, 403)

    def test_confirmation_requires_preview_binding(self):
        # Check confirmation requires preview binding.
        old = self.prepare()
        new = self.call('message', message='quantity 6').json()['pending']
        self.assertNotEqual(old['preview_id'], new['preview_id'])
        self.assertEqual(self.call('confirm', preview_id=old['preview_id']).status_code, 403)
        self.assertEqual(self.call('confirm').status_code, 403)
        self.assertEqual(digest(self.path), self.before)
        self.assertIn('Saved in test workbook', self.call('confirm', preview_id=new['preview_id']).json()['history'][-1]['content'])

    def test_dashboard_authorized_and_logout(self):
        # Check dashboard authorized and logout.
        url = '/api/dashboard/SL-001'
        self.login()
        self.assertEqual(self.client.get(url, params={'actor': self.actor}).status_code, 200)
        self.call('logout')
        self.assertEqual(self.client.get(url, params={'actor': self.actor}).status_code, 403)

    def test_original_protected(self):
        # Check original protected.
        p = preview(self.original, self.draft, self.meta, self.actor)
        with self.assertRaises(PermissionError):
            save(self.original, p, self.meta, self.actor, True)
if __name__ == '__main__':
    unittest.main()

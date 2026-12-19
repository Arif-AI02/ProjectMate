# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import tempfile
import shutil
import json
from pathlib import Path
from datetime import date
from check_risks import report
from record_purchase import preview, save, digest
from search_pdfs import search
from openpyxl import load_workbook
ROOT = Path(__file__).resolve().parents[1] / 'projects'


class Tests(unittest.TestCase):

    def test_budget(self):
        # Check budget.
        r = report(ROOT / 'SL-001/budget.xlsx', date(2026, 12, 15))
        c = {x['category']: x for x in r['categories']}
        self.assertEqual(c['Marketing & Promotion']['forecast'], 428000)
        self.assertIsNone(c['Software & Platforms']['forecast'])

    def test_search(self):
        # Check search.
        self.assertTrue(search(ROOT / 'SL-001/docs', 'approval threshold'))

    def test_purchase(self):
        # Check purchase.
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'budget_test_copy.xlsx'
            shutil.copy2(ROOT / 'PM-DEMO-001/budget.xlsx', p)
            meta = json.loads((ROOT / 'PM-DEMO-001/project.json').read_text())
            actor = meta['owners'][0]
            d = dict(status='Paid', date='2026-12-15', category='Laptops', description='Laptop order', quantity=4, unit_cost=2000, approval_ref='APR002', supplier='Demo supplier', po_ref='PO-118', tx_id='TX-NEW', planned=True)
            before = digest(p)
            with self.assertRaises(PermissionError):
                preview(p, d, meta, 'Guest')
            plan = preview(p, d, meta, actor)
            with self.assertRaises(PermissionError):
                save(p, plan, meta, actor)
            self.assertEqual(digest(p), before)
            save(p, plan, meta, actor, True)
            b = load_workbook(p)
            self.assertEqual(b['Commitments']['A2'].value, 'Closed')
            self.assertTrue(b['Summary']['B2'].value.startswith('='))
            b.close()
            with self.assertRaises(ValueError):
                preview(p, d, meta, actor)
            self.assertTrue((p.parent / 'audit.jsonl').exists())
if __name__ == '__main__':
    unittest.main()

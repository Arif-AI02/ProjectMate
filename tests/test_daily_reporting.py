# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import tempfile
import shutil
import hashlib
import json
from pathlib import Path
from datetime import date
from unittest.mock import patch
from scheduler import execute
from daily_report import build
from openpyxl import load_workbook


class DailyTests(unittest.TestCase):

    def test_delivery(self):
        # Check delivery.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            w = p / 'budget.xlsx'
            s = p / 'history.json'
            shutil.copyfile('projects/SL-001/budget.xlsx', w)
            original = w.read_bytes()
            today = date(2026, 12, 19)
            with patch('scheduler.send') as send:
                execute(w, s, today, 'SL-001', 'BDT', True)
                self.assertEqual(sum(('daily project report' in c.args[0] for c in send.call_args_list)), 1)
                send.reset_mock()
                execute(w, s, today, 'SL-001', 'BDT', True)
                send.assert_not_called()
                execute(w, s, date(2026, 12, 20), 'SL-001', 'BDT', True)
                self.assertEqual(sum(('daily project report' in c.args[0] for c in send.call_args_list)), 1)
            self.assertEqual(original, w.read_bytes())
            body = build(w, today, 'SL-001', 'BDT')
            self.assertIn('1,800,000.00', body)
            self.assertIn('Total forecast: Unknown', body)
            b = load_workbook(w)
            b['Allocations']['B2'] = 310000
            b.save(w)
            b.close()
            self.assertIn('1,810,000.00', build(w, today, 'SL-001', 'BDT'))

    def test_retry(self):
        # Check retry.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            w = Path('projects/SL-001/budget.xlsx')
            s = p / 'history.json'
            today = date(2026, 12, 19)
            with patch('scheduler.send', side_effect=RuntimeError('SMTP failed')):
                with self.assertRaises(RuntimeError):
                    execute(w, s, today, 'SL-001', 'BDT', True)
            self.assertNotIn('day', json.loads(s.with_suffix('.delivery.json').read_text()))
            with patch('scheduler.send') as send:
                execute(w, s, today, 'SL-001', 'BDT', True)
                self.assertTrue(any(('daily project report' in c.args[0] for c in send.call_args_list)))
if __name__ == '__main__':
    unittest.main()

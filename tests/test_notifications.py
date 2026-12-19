# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import tempfile
import shutil
import os
from pathlib import Path
from datetime import date
from unittest.mock import patch
from openpyxl import load_workbook
from notifications import run
from scheduler import execute
from weekly_report import build


class MonitoringTests(unittest.TestCase):

    def setUp(self):
        # Handle setUp.
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.book = self.root / 'copy.xlsx'
        self.state = self.root / 'history.json'
        shutil.copyfile(os.getenv('PM_TEST_WORKBOOK', 'projects/SL-001/budget.xlsx'), self.book)
        self.today = date(2026, 12, 15)

    def test_detection_and_dedup(self):
        # Check detection and dedup.
        events = run(self.book, self.state, self.today)
        self.assertTrue(any((e['key'] == 'budget:Marketing & Promotion' for e in events)))
        self.assertEqual(run(self.book, self.state, self.today), [])

    def test_transition_and_resolution(self):
        # Check transition and resolution.
        run(self.book, self.state, self.today)
        events = run(self.book, self.state, date(2026, 12, 16))
        self.assertTrue(any((e['key'] == 'task:T005' and e['current_status'] == 'Overdue' for e in events)))
        w = load_workbook(self.book)
        s = w['Tasks']
        h = {c.value: c.column for c in s[1]}
        for i in range(2, s.max_row + 1):
            if s.cell(i, h['Task ID']).value == 'T005':
                s.cell(i, h['Status']).value = 'Completed'
        w.save(self.book)
        w.close()
        events = run(self.book, self.state, date(2026, 12, 16))
        self.assertTrue(any((e['event'] == 'resolved' and e['current_status'] == 'Completed' for e in events)))

    def test_report(self):
        # Check report.
        body = build(self.book, self.today, 'SL-001', 'BDT')
        self.assertIn('Marketing & Promotion', body)
        self.assertIn('T005', body)

    def test_scheduler_retry(self):
        # Check scheduler retry.
        original = self.book.read_bytes()
        with patch('scheduler.send', side_effect=RuntimeError('offline')):
            with self.assertRaises(RuntimeError):
                execute(self.book, self.state, self.today, 'SL-001', 'BDT', True)
        with patch('scheduler.send') as send:
            execute(self.book, self.state, self.today, 'SL-001', 'BDT', True)
            self.assertEqual(send.call_count, 3)
            execute(self.book, self.state, self.today, 'SL-001', 'BDT', True)
            self.assertEqual(send.call_count, 3)
        self.assertEqual(original, self.book.read_bytes())
if __name__ == '__main__':
    unittest.main()

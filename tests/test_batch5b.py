# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import json
import unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from pm_engine import respond, fast_route
from check_risks import report
from fast_documents import direct_answer


class EvaluationCorrections(unittest.TestCase):
    folder = Path('evaluation_5a/fixture/SOL-EVAL-001')

    def ask(self, q):
        # Handle ask.
        meta = json.loads((self.folder / 'project.json').read_text())
        with patch('pm_engine.report', lambda p: report(p, date(2026, 12, 17))), patch('pm_engine.route', side_effect=AssertionError('Unexpected model routing')):
            return respond(q, dict(history=[], draft=None, pending=None, context=None), self.folder, self.folder / 'budget.xlsx', meta, meta['owners'][0], False)

    def test_completion(self):
        # Check completion.
        self.assertIn('28 February 2027', self.ask('When is planned completion?'))

    def test_roof(self):
        # Check roof.
        r = self.ask('What is required for roof access?')
        self.assertIn('documented weather check', r)
        self.assertIn('acceptance.pdf', r)

    def test_budget(self):
        # Check budget.
        r = self.ask('Show the budget status')
        self.assertIn('62,000', r)
        self.assertIn('Training', r)

    def test_due_soon(self):
        # Check due soon.
        r = self.ask('Which tasks are due soon?')
        self.assertIn('S02', r)
        self.assertIn('S03', r)
        self.assertNotIn('S01', r)

    def test_overdue_owners(self):
        # Check overdue owners.
        r = self.ask('Show overdue tasks and their owners')
        self.assertIn('S01', r)
        self.assertIn('Eva Silva', r)
        self.assertNotIn('S02', r)

    def test_calendar_week(self):
        # Check calendar week.
        r = self.ask('What tasks are due this calendar week?')
        self.assertIn('S01', r)
        self.assertIn('S02', r)
        self.assertNotIn('S03', r)

    def test_overdu(self):
        # Check overdu.
        self.assertIn('S01', self.ask('Show overdu tasks'))

    def test_exced(self):
        # Check exced.
        self.assertIn('4,000.00', self.ask('Are we going to exced the panel budgt?'))

    def test_battery(self):
        # Check battery.
        r = self.ask('What is the battery model number?')
        self.assertIn('excluded', r)
        self.assertIn('charter.pdf', r)

    def test_unrelated(self):
        # Check unrelated.
        self.assertIsNone(direct_answer(self.folder / 'docs', 'What is the inverter model number?'))

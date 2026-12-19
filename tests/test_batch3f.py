# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
from pathlib import Path
from unittest.mock import patch
from pm_engine import fast_route, respond, overall_forecast
from fast_documents import direct_answer
from performance_log import record, route_trace
import tempfile
import csv
import json


class Batch3F(unittest.TestCase):

    def test_typo(self):
        # Check typo.
        self.assertEqual(fast_route('Wht is our totl aproved budgt?')['intent'], 'budget_total')

    def test_overall_context(self):
        # Check overall context.
        d = fast_route('Are we going to exceed our overall budget?', {'intent': 'budget_status', 'category': 'Marketing & Promotion'})
        self.assertEqual(d['intent'], 'budget_overrun')
        self.assertIsNone(d['category'])

    def test_workbook(self):
        # Check workbook.
        folder = Path('projects/SL-001')
        project = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))
        thread = {'history': [], 'draft': None, 'pending': None, 'context': {'intent': 'budget_status', 'category': 'Marketing & Promotion'}}
        with patch('pm_engine.route', side_effect=AssertionError('unexpected model routing')):
            reply = respond('Are we going to exceed our overall budget?', thread, folder, folder / 'budget.xlsx', project, 'Ariful', False)
            self.assertIn('Software & Platforms', reply)
            self.assertIn('cannot be confirmed', reply)
            self.assertIn('28,000', reply)
            reply = respond('Wht is our totl aproved budgt?', thread, folder, folder / 'budget.xlsx', project, 'Ariful', False)
            self.assertIn('total approved budget is **BDT 1,800,000.00**', reply)

    def test_complete_forecast(self):
        # Check complete forecast.
        cats = [dict(category='A', forecast=110, budget=100), dict(category='B', forecast=70, budget=100)]
        self.assertIn('No overall forecast overrun', overall_forecast(cats, 'BDT'))
        cats[1]['forecast'] = 110
        self.assertIn('Expected project overrun: BDT 20.00', overall_forecast(cats, 'BDT'))

    def test_paragraph(self):
        # Check paragraph.
        text = direct_answer(Path('projects/SL-001/docs'), 'Explain the StartLine project in detail.')
        self.assertIn('Courses cover Scratch', text)
        self.assertIn('[S1] project_charter.pdf', text)

    def test_route_log(self):
        # Check route log.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'log.csv'
            record(p, 'SL-001', 'final', 10, None, 0, 'command > budget_total')
            with p.open() as f:
                self.assertEqual(next(csv.DictReader(f))['route'], 'command > budget_total')

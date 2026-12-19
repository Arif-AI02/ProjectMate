# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import json
import unittest
from pathlib import Path
from unittest.mock import patch
from pm_engine import respond, match_category


class RoutingTests(unittest.TestCase):

    def ask(self, project, question, context=None):
        # Handle ask.
        folder = Path('projects') / project
        meta = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))
        thread = dict(history=[], draft=None, pending=None, context=context)
        with patch('pm_engine.route', side_effect=AssertionError('model routing')), patch('pm_engine.answer', side_effect=AssertionError('PDF routing')):
            return respond(question, thread, folder, folder / 'budget.xlsx', meta, meta['owners'][0], False)

    def test_laptop(self):
        # Check laptop.
        r = self.ask('PM-DEMO-001', 'Are we going to exceed the laptop budget?')
        self.assertIn('RM 56,000.00', r)
        self.assertIn('RM 6,000.00', r)

    def test_unknown(self):
        # Check unknown.
        r = self.ask('SL-001', 'Are we going to exceed the laptop budget?')
        self.assertIn('Unknown or ambiguous budget category', r)
        self.assertNotIn('1,800,000', r)

    def test_marketing(self):
        # Check marketing.
        self.assertIn('BDT 28,000.00', self.ask('SL-001', 'What about marketing?', {'intent': 'doc_question'}))

    def test_plural(self):
        # Check plural.
        self.assertEqual(match_category('laptop', ['Laptops', 'Networking']), 'Laptops')

    def test_totals(self):
        # Check totals.
        self.assertIn('RM 70,000.00', self.ask('PM-DEMO-001', 'What is our total approved budget?'))
        self.assertIn('BDT 1,800,000.00', self.ask('SL-001', 'What is our total approved budget?'))

# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import json
from pathlib import Path
from unittest.mock import patch
from pm_engine import respond, fast_route


class MetadataSpeed(unittest.TestCase):

    def test_names(self):
        # Check names.
        for folder in Path('projects').iterdir():
            if not (folder / 'project.json').exists():
                continue
            meta = json.loads((folder / 'project.json').read_text())
            for q in ['what is my project name?', 'What is our project name?', 'Project name', 'What is the project called?']:
                with patch('pm_engine.route', side_effect=AssertionError('router called')), patch('pm_engine.answer', side_effect=AssertionError('AI answer called')):
                    thread = dict(history=[], draft=None, pending=None, context={})
                    r = respond(q, thread, folder, folder / 'budget.xlsx', meta, meta['owners'][0], False)
                    self.assertIn(meta['name'], r)
                    self.assertIn('project.json', r)

    def test_fields(self):
        # Check fields.
        for q, field in [('What is my project ID?', 'project_id'), ('What is our project currency?', 'currency'), ('Who are the project owners?', 'owners')]:
            self.assertEqual(fast_route(q)['field'], field)

    def test_document_and_safety(self):
        # Check document and safety.
        self.assertEqual(fast_route('What is my project mission?')['intent'], 'doc_question')
        self.assertIsNone(fast_route('Change my project name to X'))
        self.assertIsNone(fast_route('Record a purchase for my project name'))

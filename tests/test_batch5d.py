import json, unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from pm_engine import respond, fast_route
from check_risks import report

class FinalRouting(unittest.TestCase):
    folder=Path('evaluation_5c/fixture/SOL-EVAL-001')
    def ask(self,q):
        meta=json.loads((self.folder/'project.json').read_text())
        with patch('pm_engine.report',lambda p:report(p,date(2026,12,17))), patch('pm_engine.route',side_effect=AssertionError('Unexpected model routing')):
            return respond(q,dict(history=[],draft=None,pending=None,context={'intent':'budget_status','category':'Panels'}),self.folder,self.folder/'budget.xlsx',meta,meta['owners'][0],False)
    def test_total(self):
        for q in ['What is the total project budget?','Show total approved project budget']:
            self.assertIn('105,000.00',self.ask(q))
    def test_forecast(self):
        for q in ['Will the overall project exceed its budget?','Will our project exceed the approved budget?']:
            r=self.ask(q)
            for value in ['96,000.00','105,000.00','9,000.00','No overall forecast overrun']: self.assertIn(value,r)
    def test_overdue(self):
        for q in ['List overdue tasks and their owners','Identify overdue tasks']:
            r=self.ask(q); self.assertIn('S02',r); self.assertIn('Eva Silva',r)
            for other in ['S01','S03','S06']: self.assertNotIn(other,r)
    def test_missing_date(self):
        for q in ['Which tasks have no due date?','List tasks without deadlines']:
            r=self.ask(q); self.assertIn('S06',r); self.assertIn('Safety briefing',r)
            for other in ['S01','S02','S03']: self.assertNotIn(other,r)
    def test_typo(self):
        r=self.ask('Show overdu task owners'); self.assertIn('S02',r); self.assertIn('Eva Silva',r); self.assertNotIn('S06',r)
        self.assertIsNone(fast_route('What is the policy for overdue task owners?'))

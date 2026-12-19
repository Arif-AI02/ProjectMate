# Tests the reported live conversation failures.
# Uses real sample workbooks without saving any purchases.
import json
from pathlib import Path
from unittest.mock import patch
from pm_engine import respond
from fast_documents import direct_answer

def test_live_conversation():
    folder = Path('projects/SL-001')
    project = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))
    thread = dict(history=[], draft=None, pending=None, context={})
    path = folder / 'budget.xlsx'
    before = path.read_bytes()
    def ask(message):
        return respond(message, thread, folder, path, project, project['owners'][0], True)
    with patch('pm_engine.route', side_effect=AssertionError('unexpected model routing')):
        assert 'Specify Paid' in ask('I want to purchase 5 robotics kits at BDT 2500 each.')
        assert 'purchase date' in ask('paid')
        assert 'transaction ID' in ask('The purchase date is 2026-12-19, under Equipment & Kits. The approval reference is APR-TEST-019, the supplier is Robotics Bangladesh, and yes, it was a planned purchase.')
        assert 'preview' in ask('The purchase has been paid. The transaction reference is TXN-TEST-019.')
        assert 'preview' in ask('Actually, change the quantity from 5 to 7.')
        assert thread['pending']['draft']['total_cost'] == 17500
        assert thread['pending']['draft']['supplier'] == 'Robotics Bangladesh'
        assert '138,000' in ask('How much have we spent on marketing?')
        assert '28,000' in ask('Which categories are forecast to exceed their budget?')
        assert 'Owner' in ask('Which tasks are overdue and who is responsible?')
        assert 'Suggested actions' in ask('What actions should we take to reduce project risks?')
        assert 'cancelled' in ask('Cancel this purchase.')
        assert thread['draft'] is None and thread['pending'] is None
        assert '138,000' in ask('How much did we spnd on markting?')
    assert path.read_bytes() == before

def test_charter_answers():
    folder = Path('projects/SL-001/docs')
    assert 'Bangladesh' in direct_answer(folder, 'What is StartLine?')
    assert 'The vision is' in direct_answer(folder, 'What is the mission and vision of StartLine?')

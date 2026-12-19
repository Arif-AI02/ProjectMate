# Tests the exact purchase messages reported during live use.
# Checks preview, corrections and confirmed saving on a temporary workbook.
import json
import shutil
from pathlib import Path
from unittest.mock import patch
from pm_engine import respond, purchase_step
from record_purchase import save
from check_risks import report

MESSAGE = ('Record a purchase of 10 robotics kits at BDT 2500 each. '
           'The purchase date is 2026-12-20. Budget category: Equipment & Kits. '
           'Status: Paid. Supplier: Robotics Bangladesh. Approval reference: APR-TEST-020. '
           'Transaction reference: TXN-TEST-020. Planned purchase: No.')

def test_exact_purchase_and_save(tmp_path):
    folder = Path('projects/SL-001')
    project = json.loads((folder / 'project.json').read_text(encoding='utf-8-sig'))
    actor = project['owners'][0]
    path = tmp_path / 'budget_test_copy.xlsx'
    shutil.copyfile(folder / 'budget.xlsx', path)
    before = path.read_bytes()
    thread = dict(history=[], draft=None, pending=None, context={})
    with patch('pm_engine.route', side_effect=AssertionError('model routing')), patch('pm_engine.extract_purchase', side_effect=AssertionError('model extraction')):
        assert 'authentication' in respond(MESSAGE, thread, folder, path, project, actor, False)
        assert 'preview' in respond(MESSAGE, thread, folder, path, project, actor, True)
        d = thread['pending']['draft']
        assert d['description'] == 'robotics kits'
        assert d['quantity'] == 10 and d['unit_cost'] == 2500 and d['total_cost'] == 25000
        assert d['planned'] is False and d['tx_id'] == 'TXN-TEST-020'
        assert d['supplier'] == 'Robotics Bangladesh' and d['approval_ref'] == 'APR-TEST-020'
        assert d['date'] == '2026-12-20' and d['status'] == 'Paid' and d['category'] == 'Equipment & Kits'
        assert 'preview' in respond('Item description: Robotics kits', thread, folder, path, project, actor, True)
        assert path.read_bytes() == before
        save(path, thread['pending'], project, actor, confirmed=True)
        equipment = next(r for r in report(path)['categories'] if r['category'] == 'Equipment & Kits')
        assert equipment['spent'] == 128100
        assert equipment['forecast'] == 268100

def test_description_followups():
    with patch('pm_engine.extract_purchase', side_effect=AssertionError('model extraction')):
        for message in ['Description: Robotics kits', 'Item description: Robotics kits', 'Set description to Robotics kits.', 'Item description: Robotics kits\nQuantity: 10\nUnit price: 2500']:
            draft = purchase_step(message, {'planned': False}, [])
            assert draft['description'] == 'Robotics kits'
            assert draft['planned'] is False

# Tests fast answers without unnecessary AI calls.
# Checks fresh workbook reads and single-call document advice.
import json
from pathlib import Path
from unittest.mock import patch
import pm_engine as engine
import ask_pdf


def test_fast_paths():
    folder = Path('projects/SL-001')
    project = json.loads((folder / 'project.json').read_text())
    thread = dict(history=[], draft=None, pending=None, context={})
    def ask(q):
        return engine.respond(q, thread, folder, folder / 'budget.xlsx', project, project['owners'][0], True)
    with patch.object(engine, 'route', side_effect=AssertionError('AI router called')), patch.object(ask_pdf, 'complete', side_effect=AssertionError('AI generation called')), patch.object(engine, 'report', wraps=engine.report) as read:
        assert 'Bangladesh' in ask('What is StartLine?')
        assert 'Bangladesh' in ask('Summarise the entire StartLine project.')
        assert read.call_count == 0
        assert '138,000' in ask('How much have we spent on marketing?')
        assert read.call_count == 1
        assert '138,000' in ask('How much did we spnd on markting?')
        assert read.call_count == 2


def test_advice_one_generation():
    pages = [{'file': 'rules.pdf', 'page': 1, 'text': 'Review progress weekly.'}]
    with patch.object(ask_pdf, 'search', return_value=pages), patch.object(ask_pdf, 'complete', return_value='Review progress weekly [S1].') as model:
        assert 'rules.pdf, page 1' in ask_pdf.advice(Path('.'), 'Suggest a review process')
        assert model.call_count == 1

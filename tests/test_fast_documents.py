import unittest
from unittest.mock import patch
from pathlib import Path
import fast_documents as f
import ask_pdf
class FastDocumentsTests(unittest.TestCase):
    def test_extract_without_model(self):
        pages=[{'file':'project_charter.pdf','page':1,'text':'Demo\nProject Charter\nSynthetic demonstration document | D\nPurpose\nOnline lessons.'}]
        with patch.object(f,'signature',return_value=()),patch.object(f,'extracted',return_value=pages),patch.object(ask_pdf,'model_id',side_effect=AssertionError('AI called')):
            result=ask_pdf.answer(Path('.'),'Explain the project in detail.')
            self.assertIn('Online lessons.',result); self.assertIn('project_charter.pdf, page 1',result)
    def test_unrelated(self):
        self.assertIsNone(f.direct_answer(Path('.'),'What is our office address?'))
    def test_missing(self):
        with patch.object(f,'signature',return_value=()),patch.object(f,'extracted',return_value=[]):
            self.assertIsNone(f.direct_answer(Path('.'),'Explain the project in detail.'))

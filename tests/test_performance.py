# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import tempfile
import threading
import json
from pathlib import Path
from unittest.mock import patch
import ask_pdf as a
import search_pdfs as s


class PerformanceTests(unittest.TestCase):

    def test_signature_changes(self):
        # Check signature changes.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'a.pdf'
            p.write_bytes(b'a')
            old = s.signature(d)
            p.write_bytes(b'b')
            self.assertNotEqual(old, s.signature(d))

    def test_cache(self):
        # Check cache.
        with tempfile.TemporaryDirectory() as d, patch.object(a, 'model_id', return_value='test'), patch.object(a, '_answer', return_value='Fact [S1]') as f:
            p = Path(d)
            a.answer(p, 'question')
            a.answer(p, 'question')
            self.assertEqual(f.call_count, 1)
            (p / 'a.pdf').write_bytes(b'changed')
            a.answer(p, 'question')
            self.assertEqual(f.call_count, 2)

    def test_cancel(self):
        # Check cancel.
        e = threading.Event()
        e.set()
        token = a.stream_context.set((e, lambda x: None))
        try:
            with self.assertRaises(a.Cancelled):
                a.complete('system', 'question')
        finally:
            a.stream_context.reset(token)

    def test_stream(self):
        # Check stream.
        import io
        lines = [{'choices': [{'delta': {'content': 'Hello'}, 'finish_reason': None}]}, {'choices': [{'delta': {}, 'finish_reason': 'stop'}]}]
        raw = b''.join((b'data: ' + json.dumps(x).encode() + b'\n\n' for x in lines)) + b'data: [DONE]\n\n'
        seen = []
        token = a.stream_context.set((threading.Event(), seen.append))
        try:
            with patch.object(a, 'model_id', return_value='test'), patch.object(a, 'urlopen', return_value=io.BytesIO(raw)):
                self.assertEqual(a.complete('system', 'question', visible=True), 'Hello')
                self.assertEqual(seen, ['Hello'])
        finally:
            a.stream_context.reset(token)
if __name__ == '__main__':
    unittest.main()

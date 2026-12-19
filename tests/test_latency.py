# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import csv
import tempfile
import unittest
from pathlib import Path
from performance_log import record


class LatencyTest(unittest.TestCase):

    def test_append(self):
        # Check append.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'research' / 'latency.csv'
            record(p, 'SL-001', 'final', 12.345, None, 0)
            record(p, 'SL-001', 'incomplete', 100, 20, 4)
            with p.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]['elapsed_ms'], '12.35')
            self.assertEqual(rows[0]['first_token_ms'], '')
            self.assertEqual(rows[1]['outcome'], 'incomplete')
            self.assertEqual(rows[1]['streamed_tokens_events'], '4')

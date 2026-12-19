# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import os
import io
import json
from unittest.mock import patch
from urllib.error import URLError, HTTPError
import ask_pdf as a
from inference_config import endpoints


class GPUIntegration(unittest.TestCase):

    def setUp(self):
        # Handle setUp.
        self.env = patch.dict(os.environ, {'PROJECTMATE_REMOTE_URL': 'https://example.invalid/v1', 'PROJECTMATE_REMOTE_KEY': 'test', 'PROJECTMATE_REMOTE_CONSENT': 'yes'}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_consent(self):
        # Check consent.
        os.environ.pop('PROJECTMATE_REMOTE_CONSENT')
        self.assertRaises(ValueError, endpoints)

    def test_http_rejected(self):
        # Check http rejected.
        os.environ['PROJECTMATE_REMOTE_URL'] = 'http://example.invalid/v1'
        self.assertRaises(ValueError, endpoints)

    def test_fallback(self):
        # Check fallback.
        with patch.object(a, '_complete', side_effect=[URLError('offline'), 'local']) as f:
            self.assertEqual(a.complete('s', 'u'), 'local')
            self.assertEqual(f.call_count, 2)

    def test_no_retry_after_output(self):

        # Check no retry after output.
        def fail(*args):
            # Handle fail.
            args[-1][0] = True
            raise URLError('offline')
        with patch.object(a, '_complete', side_effect=fail) as f:
            self.assertRaises(URLError, a.complete, 's', 'u')
            self.assertEqual(f.call_count, 1)

    def test_auth_failure_no_fallback(self):
        # Check auth failure no fallback.
        with patch.object(a, '_complete', side_effect=HTTPError('url', 401, 'denied', {}, None)) as f:
            self.assertRaises(HTTPError, a.complete, 's', 'u')
            self.assertEqual(f.call_count, 1)

    def test_local_default(self):
        # Check local default.
        os.environ.pop('PROJECTMATE_REMOTE_URL')
        self.assertEqual(endpoints(), [('http://127.0.0.1:8080/v1', False)])

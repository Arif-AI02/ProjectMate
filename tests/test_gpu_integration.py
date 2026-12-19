import unittest, os, io, json
from unittest.mock import patch
from urllib.error import URLError, HTTPError
import ask_pdf as a
from inference_config import endpoints
class GPUIntegration(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'PROJECTMATE_REMOTE_URL':'https://example.invalid/v1','PROJECTMATE_REMOTE_KEY':'test','PROJECTMATE_REMOTE_CONSENT':'yes'},clear=True);self.env.start();self.addCleanup(self.env.stop)
    def test_consent(self):
        os.environ.pop('PROJECTMATE_REMOTE_CONSENT');self.assertRaises(ValueError,endpoints)
    def test_http_rejected(self):
        os.environ['PROJECTMATE_REMOTE_URL']='http://example.invalid/v1';self.assertRaises(ValueError,endpoints)
    def test_fallback(self):
        with patch.object(a,'_complete',side_effect=[URLError('offline'),'local']) as f:
            self.assertEqual(a.complete('s','u'),'local');self.assertEqual(f.call_count,2)
    def test_no_retry_after_output(self):
        def fail(*args): args[-1][0]=True;raise URLError('offline')
        with patch.object(a,'_complete',side_effect=fail) as f:
            self.assertRaises(URLError,a.complete,'s','u');self.assertEqual(f.call_count,1)
    def test_auth_failure_no_fallback(self):
        with patch.object(a,'_complete',side_effect=HTTPError('url',401,'denied',{},None)) as f:
            self.assertRaises(HTTPError,a.complete,'s','u');self.assertEqual(f.call_count,1)
    def test_local_default(self):
        os.environ.pop('PROJECTMATE_REMOTE_URL');self.assertEqual(endpoints(),[('http://127.0.0.1:8080/v1',False)])

# Tests a part of ProjectMate.
# Checks expected results using repeatable test cases.

import unittest
import test_batch4ab
import pm_web


class HistoryChecks(unittest.TestCase):

    def test_history_restart(self):
        # Check history restart.
        t = test_batch4ab.SecurityPurchase()
        t.setUp()
        try:
            t.call('message', message='What is our total approved budget?')
            t.call('rename', message='Budget review')
            t.login()
            pm_web.sessions.clear()
            r = t.call('view').json()
            self.assertEqual(r['titles']['test'], 'Budget review')
            self.assertTrue(r['history'])
            self.assertFalse(r['authorized'])
            self.assertIsNone(r['pending'])
            t.call('delete')
            self.assertNotIn('test', t.call('view').json()['titles'])
        finally:
            t.tearDown()
            t.doCleanups()

    def test_preview_restart(self):
        # Check preview restart.
        t = test_batch4ab.SecurityPurchase()
        t.setUp()
        try:
            p = t.prepare()
            pm_web.sessions.clear()
            t.login()
            self.assertEqual(t.call('confirm', preview_id=p['preview_id']).status_code, 403)
        finally:
            t.tearDown()
            t.doCleanups()

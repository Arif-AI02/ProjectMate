"""Local integration tests; all writes use temporary project copies."""
import json, os, shutil, tempfile, unittest, gc
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pm_web, pm_history
from record_purchase import preview, save, digest
from check_risks import rows
ROOT=Path(__file__).resolve().parents[1]
class SecurityPurchase(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.addCleanup(gc.collect)
  self.root=Path(self.tmp.name); self.folder=self.root/'SL-001'; self.folder.mkdir()
  for name in ('project.json','budget.xlsx'): shutil.copy2(ROOT/'projects/SL-001'/name,self.folder/name)
  self.original=self.folder/'budget.xlsx'; self.path=self.folder/'budget_test_copy.xlsx'; shutil.copy2(self.original,self.path)
  self.meta=json.loads((self.folder/'project.json').read_text(encoding='utf-8-sig')); self.actor=self.meta['owners'][0]
  self.before=digest(self.path); self.original_hash=digest(self.original)
  for p in (patch.dict(os.environ,{'PROJECTMATE_DATA':str(self.root),'PROJECTMATE_MANAGER_PASSWORD':'isolated-test-password'}),patch.object(pm_history,'DB',self.root/'history.sqlite3'),patch.object(pm_web,'sessions',{})):
   p.start(); self.addCleanup(p.stop)
  self.client=TestClient(pm_web.app,base_url='http://127.0.0.1:8512'); self.addCleanup(self.client.close); self.client.get('/')
  self.draft=dict(status='Paid',date='2026-12-17',category='Equipment & Kits',description='Integration test sensors',quantity=3,unit_cost=123,approval_ref='TEST-APR',supplier='Test supplier',tx_id='TEST-TX',planned=True)
 def tearDown(self): self.assertEqual(digest(self.original),self.original_hash)
 def call(self,action,**kw):
  return self.client.post('/api/chat',headers={'Origin':'http://127.0.0.1:8512'},json=dict(project='SL-001',actor=self.actor,chat='test',action=action,**kw))
 def login(self): self.assertEqual(self.call('login',password='isolated-test-password').status_code,200)
 def prepare(self):
  self.login(); self.call('message',message='I bought 3 integration test sensors'); self.call('message',message='status Paid; date 2026-12-17; category Equipment & Kits; unit price 123; supplier Test supplier; approval reference TEST-APR; planned purchase; transaction ID TEST-TX')
  r=self.call('message',message='quantity 3'); self.assertEqual(r.status_code,200); self.assertIsNotNone(r.json()['pending'],r.json()); return r.json()['pending']
 def test_wrong_password(self): self.assertEqual(self.call('login',password='wrong').status_code,403); self.assertEqual(digest(self.path),self.before)
 def test_unauthorized(self):
  r=self.call('message',message='I bought 3 sensors'); self.assertIn('authentication',r.json()['history'][-1]['content']); self.assertEqual(self.call('confirm').status_code,403); self.assertEqual(digest(self.path),self.before)
 def test_origin(self):
  r=self.client.post('/api/chat',headers={'Origin':'http://example.com'},json=dict(project='SL-001',actor=self.actor,action='login')); self.assertEqual(r.status_code,403)
 def test_missing(self):
  self.login(); r=self.call('message',message='I bought 3 sensors'); self.assertIsNone(r.json()['pending']); self.assertEqual(digest(self.path),self.before)
 def test_correction_cancel(self):
  self.prepare(); r=self.call('message',message='quantity 6'); self.assertEqual(r.json()['pending']['draft']['total_cost'],738); self.call('cancel'); self.assertEqual(self.call('confirm').status_code,403); self.assertEqual(digest(self.path),self.before)
 def test_logout(self):
  self.prepare(); self.call('logout'); self.assertEqual(self.call('confirm').status_code,403); self.assertEqual(digest(self.path),self.before)
 def test_confirm_once_integrity(self):
  pending=self.prepare(); b=load_workbook(self.path); formulas=lambda w:{(s.title,c.coordinate):c.value for s in w for row in s for c in row if c.data_type=='f'}; f=formulas(b); n=len(rows(b,'Expenses')); b.close()
  self.assertEqual(digest(self.path),self.before); r=self.call('confirm',preview_id=pending['preview_id']); self.assertIn('Saved in test workbook',r.json()['history'][-1]['content']); self.assertEqual(self.call('confirm').status_code,403)
  b=load_workbook(self.path); self.assertEqual(formulas(b),f); self.assertEqual(len(rows(b,'Expenses')),n+1); b.close(); self.assertEqual([json.loads(x)['state'] for x in (self.folder/'audit.jsonl').read_text().splitlines()],['prepared','committed'])
 def test_duplicate(self):
  p=preview(self.path,self.draft,self.meta,self.actor); save(self.path,p,self.meta,self.actor,True)
  with self.assertRaises(ValueError): preview(self.path,dict(self.draft,tx_id='OTHER'),self.meta,self.actor)
 def test_dual_approval(self):
  with self.assertRaisesRegex(ValueError,'Dual approval'): preview(self.path,dict(self.draft,unit_cost=20000),self.meta,self.actor)
 def test_formula_injection(self):
  with self.assertRaises(ValueError): preview(self.path,dict(self.draft,description='=1+1'),self.meta,self.actor)
 def test_stale_workbook(self):
  p=preview(self.path,self.draft,self.meta,self.actor); b=load_workbook(self.path); b['Allocations']['B2']=123; b.save(self.path); b.close(); changed=digest(self.path)
  with self.assertRaisesRegex(ValueError,'expired'): save(self.path,p,self.meta,self.actor,True)
  self.assertEqual(digest(self.path),changed)
 def test_dashboard_requires_auth(self):
  self.assertEqual(self.client.get("/api/dashboard/SL-001").status_code,403)
 def test_confirmation_requires_preview_binding(self):
  old=self.prepare(); new=self.call("message",message="quantity 6").json()["pending"]; self.assertNotEqual(old["preview_id"],new["preview_id"]); self.assertEqual(self.call("confirm",preview_id=old["preview_id"]).status_code,403); self.assertEqual(self.call("confirm").status_code,403); self.assertEqual(digest(self.path),self.before); self.assertIn("Saved in test workbook",self.call("confirm",preview_id=new["preview_id"]).json()["history"][-1]["content"])
 def test_dashboard_authorized_and_logout(self):
  url="/api/dashboard/SL-001"; self.login(); self.assertEqual(self.client.get(url,params={"actor":self.actor}).status_code,200); self.call("logout"); self.assertEqual(self.client.get(url,params={"actor":self.actor}).status_code,403)
 def test_original_protected(self):
  p=preview(self.original,self.draft,self.meta,self.actor)
  with self.assertRaises(PermissionError): save(self.original,p,self.meta,self.actor,True)
if __name__=='__main__': unittest.main()

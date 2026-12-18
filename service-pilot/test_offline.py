import unittest,tempfile,sys,datetime,json,sqlite3,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root/p) for p in ('meshkani-pro/scripts','meshkani-pro/workbench','news-reel')]
from service_queue import Queue,facts
from ig_publish import publish_once
from look_guard import apply
ok=dict(facts=True,rights=True,brand=True,technical=True,disclosure=True,approval=True)
class Tests(unittest.TestCase):
 def setUp(self):
    temp=tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.path=Path(temp.name)
    self.q=q=Queue(self.path/'queue.db')
    for t,a in [('X','A'),('Y','B')]:
        q.register(t,a); q.switch(t,a,True)
        q.ready(t,a,'R1','reel',1,100,'a'*64,ok)
 def take(self,*_,now=10): return self.q.claim('X','A','reel','S',now,5,80)
 def test_tenant(self):
    with self.assertRaises(PermissionError): self.q.claim('X','B','reel','S',10,5,80)
 def test_paused(self):
    self.q.switch('X','A',False)
    with self.assertRaises(PermissionError): self.take()
    self.assertTrue(self.q.claim('Y','B','reel','S',10,5,80))
 def test_crosspost(self):
    self.take()
    with self.assertRaises(PermissionError): self.q.before_send('X','A','S','B','a'*64,10,80)
 def test_race(self):
    self.q.ready('X','A','R2','reel',2,100,'b'*64,ok)
    with ThreadPoolExecutor(8) as e:self.assertEqual(sum(map(bool,e.map(self.take,range(16)))),1)
 def test_deadline(self): self.assertIsNone(self.take(now=80))
 def test_expired(self):self.assertIsNone(self.q.claim('X','A','reel','S',100,5,200))
 def test_wrong_format(self):self.assertIsNone(self.q.claim('X','A','carousel','S',10,5,80))
 def test_qa(self):
    with self.assertRaises(ValueError): self.q.ready('X','A','R2','reel',1,10,'b'*64,dict(ok,rights=False))
 def test_tamper(self):
    self.take();self.assertFalse(self.q.before_send('X','A','S','A','b'*64,10,80))
 def test_restart(self):
    self.take();self.assertTrue(self.q.before_send('X','A','S','A','a'*64,10,80))
    self.q=Queue(self.path/'queue.db')
    self.assertIsNone(self.take())
    self.assertTrue(self.q.resolve('X','A','S'))
    self.assertTrue(self.q.resolve('X','A','S','media'))
    self.assertFalse(self.q.resolve('X','A','S','other'))
 def test_budgets(self):
    for t,a,c in [('X','A','R1'),('X','A','R2'),('Y','B','R1')]:
        with ThreadPoolExecutor(6) as e:
            self.assertEqual(sum(e.map(lambda i:self.q.reserve(t,a,c,str(i),3),range(8))),3)
 def test_duplicate_call(self):
    self.assertTrue(self.q.reserve('X','A','R','req',3))
    self.assertFalse(self.q.reserve('X','A','R','req',3))
 def test_facts(self):
    d={'k':dict(source='test',excerpt='association',reviewer='editor',approved_text='association')}
    self.assertTrue(facts([dict(claim='k',text='association')],d))
    with self.assertRaises(ValueError):facts([dict(claim='k',text='causation')],d)
 def test_readback(self):
    calls=[]; item={'container_id':'cid'}
    def rb(mid):
        calls.append('read')
        if calls.count('read')==1: raise TimeoutError
        return {'is_ai_generated':True}
    for _ in range(3):
        publish_once(item,'reel',{},lambda:None,publish=lambda x:calls.append('publish') or {'id':'1'},readback=rb)
    self.assertEqual(calls,['publish','read','read'])
    self.assertEqual(item['label_state'],'VERIFIED')
 def test_repeat_block(self):
    f=self.path/'block.json'
    for day in (1,2,20):
        apply({'account_wide':False,'actions':[dict(action='block',key='category:UI',until=str(datetime.date(2026,1,day)+datetime.timedelta(days=14)),evidence=[dict(reel=str(i),views_48h=12) for i in range(4)])]},f,today=datetime.date(2026,1,day))
    self.assertEqual(len(json.loads(f.read_text())['blocked']),1)
if __name__=='__main__':unittest.main(verbosity=2)

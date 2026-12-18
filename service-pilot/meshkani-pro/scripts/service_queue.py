"""Offline reference for trusted workers on a single host with persistent storage."""
import sqlite3, hashlib, json, re
from contextlib import contextmanager

def ident(x):
    if not re.fullmatch('[a-zA-Z0-9_-]{1,90}',x): raise ValueError('bad id')
    return x

def facts(script,dossier):
    if not script: raise ValueError('empty script')
    for line in script:
        ref=dossier.get(line['claim'],{})
        if not all(ref.get(k) for k in ('reviewer','source','excerpt','approved_text')) or ref['approved_text']!=line['text']:
            raise ValueError('unverified wording')
    return hashlib.sha256(json.dumps([script,dossier],sort_keys=True).encode()).hexdigest()

class Queue:
    def __init__(self,path):
        self.path=path
        with self.tx() as db:
            db.execute('CREATE TABLE IF NOT EXISTS accounts(t,a UNIQUE,enabled)')
            db.execute('CREATE TABLE IF NOT EXISTS calls(t,a,c,r,PRIMARY KEY(t,a,c,r))')
            db.execute('CREATE TABLE IF NOT EXISTS packages(t,a,c,kind,ready,expires,sha,state,slot,mid,PRIMARY KEY(t,a,c),UNIQUE(t,a,slot),UNIQUE(t,a,sha))')
    @contextmanager
    def tx(self,t=None,a=None):
        db=sqlite3.connect(self.path,timeout=8)
        try:
            db.execute('BEGIN IMMEDIATE')
            if t is not None and not db.execute('SELECT 1 FROM accounts WHERE t=? AND a=? AND enabled=1',(ident(t),ident(a))).fetchone():
                raise PermissionError('unknown or paused account')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally: db.close()
    def register(self,t,a):
        with self.tx() as db: db.execute('INSERT INTO accounts VALUES(?,?,0)',(ident(t),ident(a)))
    def switch(self,t,a,on):
        with self.tx() as db:
            if type(on)!=bool: raise ValueError('boolean required')
            if not db.execute('UPDATE accounts SET enabled=? WHERE t=? AND a=?',(on,t,a)).rowcount: raise PermissionError()
    def reserve(self,t,a,c,r,limit):
        with self.tx(t,a) as db:
            k=(t,a,ident(c))
            if db.execute('SELECT count(*) FROM calls WHERE t=? AND a=? AND c=?',k).fetchone()[0]>=limit: return False
            return bool(db.execute('INSERT OR IGNORE INTO calls VALUES(?,?,?,?)',k+(ident(r),)).rowcount)
    def ready(self,t,a,c,kind,now,expires,sha,checks):
        if kind not in ('reel','carousel') or expires<=now or not re.fullmatch('[0-9a-f]{64}',sha): raise ValueError()
        if any(checks.get(k) is not True for k in ('facts','rights','brand','technical','disclosure','approval')): raise ValueError('incomplete checks')
        with self.tx(t,a) as db:
            db.execute("INSERT INTO packages VALUES(?,?,?,?,?,?,?,'READY',NULL,NULL)",(t,a,ident(c),kind,now,expires,sha))
    def claim(self,t,a,kind,slot,now,start,end):
        if not start<=now<end:return None
        with self.tx(t,a) as db:
            if db.execute('SELECT 1 FROM packages WHERE t=? AND a=? AND slot=?',(t,a,ident(slot))).fetchone(): return None
            row=db.execute("SELECT c,sha FROM packages WHERE t=? AND a=? AND kind=? AND state='READY' AND ready<=? AND expires>? ORDER BY ready,c LIMIT 1",(t,a,kind,now,now)).fetchone()
            if row: db.execute("UPDATE packages SET state='RESERVED',slot=? WHERE t=? AND a=? AND c=?",(slot,t,a,row[0]))
            return row
    def before_send(self,t,a,slot,live_id,sha,now,end):
        if live_id!=a or now>=end: raise PermissionError('wrong destination or late')
        with self.tx(t,a) as db:
            return bool(db.execute("UPDATE packages SET state='SENT' WHERE t=? AND a=? AND slot=? AND sha=? AND state='RESERVED' AND expires>?",(t,a,slot,sha,now)).rowcount)
    def resolve(self,t,a,slot,mid=None):
        with self.tx(t,a) as db:
            return bool(db.execute("UPDATE packages SET state=?,mid=? WHERE t=? AND a=? AND slot=? AND state IN ('SENT','RECONCILE')",('PUBLISHED' if mid else 'RECONCILE',mid,t,a,slot)).rowcount)

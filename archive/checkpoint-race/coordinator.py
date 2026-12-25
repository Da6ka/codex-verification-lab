"""Offline concurrency model. Separate files for the authority, Drive and Notion.

All clients and identities here are simulated. No live connector or credentials.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3

class Conflict(Exception):
    pass

def require(test,reason):
    if not test:
        raise Conflict(reason)

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'))

def checksum(text):
    return hashlib.sha256(text.encode()).hexdigest()

@dataclass(frozen=True)
class Snapshot:
    scope: tuple
    writer: str
    epoch: int
    revision: int
    head: str

class Lab:
    """A trusted adapter derives identity and binds the base to the draft at read time."""
    def __init__(self,root):
        self.root=Path(root)

    @contextmanager
    def connection(self,store):
        db=sqlite3.connect(self.root/(store+'.sqlite'),timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def initialize(self):
        with self.connection('authority') as db:
            db.execute('CREATE TABLE state(scope TEXT PRIMARY KEY, rev INTEGER, body TEXT)')
        for store in ('drive','notion'):
            with self.connection(store) as db:
                # The remote mocks deliberately permit duplicates and late delivery.
                db.execute('CREATE TABLE items(scope TEXT, operation TEXT, body TEXT)')

    def seed(self,scope,owner='A'):
        # Synthetic onboarding only. Workspace, report ID and period identify a stream.
        item=dict(op='v1',parent=None,number=1,hash=checksum('baseline'))
        self.append('drive',scope,'v1','baseline')
        self.append('notion',scope,'v1',encode(item))
        with self.connection('authority') as db:
            db.execute('INSERT INTO state VALUES(?,1,?)',
                (encode(scope),encode(dict(writer=owner,epoch=1,history=[item],pending=None))))

    def read(self,scope):
        with self.connection('authority') as db:
            row=db.execute('SELECT rev,body FROM state WHERE scope=?',(encode(scope),)).fetchone()
        require(row,'unknown-scope')
        return row[0],json.loads(row[1])

    def cas(self,scope,expected,state):
        # This one statement is the ONLY place the authority changes after creation.
        with self.connection('authority') as db:
            changed=db.execute('UPDATE state SET body=?,rev=rev+1 WHERE scope=? AND rev=?',
                               (encode(state),encode(scope),expected)).rowcount
            require(changed==1,'stale-revision')

    def append(self,store,scope,op,body):
        with self.connection(store) as db:
            db.execute('INSERT INTO items VALUES(?,?,?)',(encode(scope),op,body))

    def items(self,store,scope,op=None):
        with self.connection(store) as db:
            rows=db.execute('SELECT operation,body FROM items WHERE scope=? ORDER BY rowid',
                            (encode(scope),)).fetchall()
        return [r for r in rows if op is None or r[0]==op]

    def verify(self,scope,state):
        """Check committed evidence, duplicate keys and unrecognized records on both sides."""
        pending=state['pending']
        for store in ('drive','notion'):
            found={}
            for op,body in self.items(store,scope):
                require(op not in found,'duplicate-'+store)
                found[op]=body
            for item in state['history']:
                body=found.pop(item['op'],None)
                require(body is not None,'missing-'+store)
                good=checksum(body)==item['hash'] if store=='drive' else body==encode(item)
                require(good,'drift-'+store)
            if pending:
                item=pending['item']
                body=found.pop(item['op'],None)
                if body is not None:
                    good=checksum(body)==item['hash'] if store=='drive' else body==encode(item)
                    require(good,'drift-'+store)
            require(not found,'foreign-'+store)

    def checkout(self,scope,writer):
        rev,state=self.read(scope)
        require(not state['pending'],'pending')
        require(writer and writer==state['writer'],'not-writer')
        self.verify(scope,state)
        return Snapshot(scope,writer,state['epoch'],rev,state['history'][-1]['op'])

    def release(self,snapshot,actor):
        rev,s=self.read(snapshot.scope)
        require(not s['pending'],'pending')
        require(s['writer']==actor==snapshot.writer and rev==snapshot.revision,'stale-release')
        self.verify(snapshot.scope,s)
        s.update(writer=None,epoch=s['epoch']+1)
        self.cas(snapshot.scope,rev,s)

    def appoint(self,scope,writer,expected,*,by_user):
        # Test-only representation of a trusted control-plane instruction.
        require(by_user is True and writer,'appointment-required')
        rev,s=self.read(scope)
        require(expected==rev,'stale-appointment')
        require(not s['pending'] and s['writer'] is None,'not-released')
        self.verify(scope,s)
        s.update(writer=writer,epoch=s['epoch']+1)
        self.cas(scope,rev,s)

    def reserve(self,snapshot,actor,op,body,barrier=None):
        scope=snapshot.scope
        rev,s=self.read(scope)
        require(actor==snapshot.writer==s['writer'] and s['epoch']==snapshot.epoch,'writer-revoked')
        require(op and isinstance(body,str) and body,'invalid-input')
        require(not s['pending'],'pending')
        require(all(h['op']!=op for h in s['history']),'used-key')
        require(all(h['hash']!=checksum(body) for h in s['history']),'previous-content')
        require(rev==snapshot.revision and s['history'][-1]['op']==snapshot.head,'stale-base')
        self.verify(scope,s)
        item=dict(op=op,parent=snapshot.head,number=len(s['history'])+1,hash=checksum(body))
        s['pending']=dict(item=item,stage='ready-drive',base=rev,epoch=snapshot.epoch)
        if barrier:barrier.wait(timeout=20)
        self.cas(scope,rev,s)
        return 'reserved'

    def finish(self,snapshot,actor,op,body,fault=None,barrier=None):
        """Recovery reuses the original request. Never resend an uncertain remote call."""
        scope=snapshot.scope
        while True:
            rev,s=self.read(scope)
            require(s['writer']==actor==snapshot.writer and s['epoch']==snapshot.epoch,'writer-revoked')
            p=s['pending']
            if not p:
                item=s['history'][-1]
                require(item['op']==op and item['parent']==snapshot.head and item['hash']==checksum(body),
                        'not-current-operation')
                self.verify(scope,s)
                return 'already-committed'
            item=p['item']
            require((p['base'],p['epoch'],item['op'],item['parent'],item['hash'])==
                    (snapshot.revision,snapshot.epoch,op,snapshot.head,checksum(body)),'wrong-operation')
            self.verify(scope,s)
            stage=p['stage']
            mode,store=stage.split('-')
            payload=body if store=='drive' else encode(item)
            rows=self.items(store,scope,op)
            if store=='notion':
                require(self.items('drive',scope,op)==[(op,body)],'unverified-drive')
            if mode=='ready':
                require(not rows,'unexpected-existing')
                p['stage']='sent-'+store
                if barrier:
                    barrier.wait(timeout=20)
                    barrier=None
                self.cas(scope,rev,s)
                if fault=='unknown-'+store:
                    return 'unknown-'+store
                self.append(store,scope,op,payload)
                if fault=='lost-'+store:
                    return 'unknown-'+store
                continue
            require(mode=='sent' and rows,'uncertain-'+store)
            require(rows==[(op,payload)],'unverified-'+store)
            if store=='drive':
                p['stage']='ready-notion'
                self.cas(scope,rev,s)
                if fault=='after-drive':return 'paused'
                continue
            # The only publication point. Both version-specific records must match.
            self.verify(scope,s)
            s['history'].append(item)
            s['pending']=None
            self.cas(scope,rev,s)
            if fault=='lost-commit':return 'unknown-commit'
            _,current=self.read(scope)
            require(current['history'][-1]==item,'already-superseded')
            self.verify(scope,current)
            return 'committed'

    def current(self,scope):
        return self.read(scope)[1]['history'][-1]['op']

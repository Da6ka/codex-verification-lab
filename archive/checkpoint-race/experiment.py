"""Reproducible, offline races. Run with Python 3.9+ from a scratch directory."""
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Barrier, Event
from collections import Counter
import json
import multiprocessing
import os
import sqlite3
import sys
import tempfile
from coordinator import Conflict, Lab, encode, checksum

S=('lab','report-one','2026-01')
OTHER=[('lab','report-one','2026-02'),('lab','report-two','2026-01'),('other','report-one','2026-01')]
results=[]
def record(case,**data):
    results.append(dict(case=case,**data))

def attempt(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except Conflict as e:return str(e)

@contextmanager
def fresh():
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
        db=Lab(d)
        db.initialize()
        db.seed(S)
        yield db

def submit(db,snap,op,body,**opts):
    db.reserve(snap,snap.writer,op,body)
    return db.finish(snap,snap.writer,op,body,**opts)

def legacy():
    # Two readers both check v1. A has already prepared its final unconditional update.
    with fresh() as db:
        with db.connection('notion') as con:
            con.execute('CREATE TABLE pointer(value TEXT)')
            con.execute("INSERT INTO pointer VALUES('v1')")
        def read():
            with db.connection('notion') as con:
                return con.execute('SELECT value FROM pointer').fetchone()[0]
        def write(value):
            with db.connection('notion') as con:
                con.execute('UPDATE pointer SET value=?',(value,))
        checked=Event()
        done=Event()
        def delayed():
            assert read()=='v1'
            checked.set()
            assert done.wait(timeout=10)
            write('stale-A')
            return read()
        with ThreadPoolExecutor(1) as pool:
            result=pool.submit(delayed)
            assert checked.wait(timeout=10)
            assert read()=='v1'
            write('fresh-B')
            newer=read()
            done.set()
            older=result.result()
        assert newer=='fresh-B' and older==read()=='stale-A'
        record('unconditional-pointer',after_B=newer,after_delayed_A=older,both_readbacks_passed=True)

def handoff():
    with fresh() as db:
        a=db.checkout(S,'A')
        assert attempt(db.reserve,a,'B','bad','draft')=='writer-revoked'
        assert attempt(db.appoint,S,'B',1,by_user=True)=='not-released'
        db.release(a,'A')
        assert attempt(db.appoint,S,'B',2,by_user=False)=='appointment-required'
        assert attempt(db.appoint,S,'B',1,by_user=True)=='stale-appointment'
        db.appoint(S,'B',2,by_user=True)
        b=db.checkout(S,'B')
        assert submit(db,b,'new-B','current')=='committed'
        old=attempt(db.reserve,a,'A','old-A','stale')
        assert old=='writer-revoked' and db.current(S)=='new-B'
        assert not db.items('drive',S,'old-A') and not db.items('notion',S,'old-A')
        assert attempt(db.release,a,'A')=='stale-release'
        record('explicit-handoff',late=old,current=db.current(S),stale_remote_writes=0)
        db.release(db.checkout(S,'B'),'B')
        db.appoint(S,'A',db.read(S)[0],by_user=True)
        late=attempt(db.reserve,a,'A','old-A','stale')
        assert late=='writer-revoked'
        record('A-B-A',original_epoch=a.epoch,new_epoch=db.checkout(S,'A').epoch,late=late)
        now=db.checkout(S,'A')
        assert submit(db,now,'v3','current from A')=='committed'
        wrong=attempt(db.reserve,now,'A','v4','old snapshot')
        assert wrong=='stale-base'
        record('same-owner-stale-base',late=wrong,current=db.current(S))
        assert attempt(db.reserve,db.checkout(S,'A'),'A','v3','changed')=='used-key'
        record('reused-operation',current=db.current(S),decision='used-key')

def competing(root,snap,n,barrier):
    db=Lab(root)
    op='worker-'+str(n)
    decision=attempt(db.reserve,snap,'A',op,'data-'+str(n),barrier)
    return op,decision

def parallel():
    with fresh() as db:
        snap=db.checkout(S,'A')
        count=8
        ctx=multiprocessing.get_context('spawn')
        # A filesystem rendezvous avoids any server sockets. All workers arrive AFTER reading.
        with ProcessPoolExecutor(count,mp_context=ctx) as pool:
            tasks=[pool.submit(competing,db.root,snap,i,FileBarrier(db.root,count,i)) for i in range(count)]
            pairs=[task.result(timeout=35) for task in tasks]
        winners=[op for op,status in pairs if status=='reserved']
        counts=Counter(s for _,s in pairs)
        assert len(winners)==1 and counts['stale-revision']==count-1
        op=winners[0]
        assert db.current(S)=='v1'
        assert db.finish(snap,'A',op,'data-'+op.split('-')[1])=='committed'
        assert db.current(S)==op
        for service in ('drive','notion'):
            assert len(db.items(service,S))==2
        record('one-base-eight-processes',attempts=count,outcomes=counts,versions_added=len(db.read(S)[1]['history'])-1)

class FileBarrier:
    def __init__(self,root,count,index):
        self.root,self.count,self.index=root,count,index
    def wait(self,timeout):
        import time
        (self.root/('ready-'+str(self.index))).touch(exist_ok=False)
        start=time.monotonic()
        while len(list(self.root.glob('ready-*')))<self.count:
            if time.monotonic()-start>timeout:raise TimeoutError
            time.sleep(.01)

def duplicate_race():
    with fresh() as db:
        snap=db.checkout(S,'A')
        db.reserve(snap,'A','v2','data')
        barrier=Barrier(6)
        with ThreadPoolExecutor(6) as pool:
            attempts=[pool.submit(attempt,db.finish,snap,'A','v2','data',barrier=barrier) for _ in range(6)]
            outcomes=Counter(t.result() for t in attempts)
        assert outcomes=={'committed':1,'stale-revision':5}
        assert all(len(db.items(store,S,'v2'))==1 for store in ('drive','notion'))
        record('six-dispatchers',outcomes=outcomes,drive_records=1,notion_records=1)

def recovery():
    for fault in ['after-drive','lost-drive','lost-notion','lost-commit','unknown-drive','unknown-notion']:
        with fresh() as db:
            a=db.checkout(S,'A')
            initial=submit(db,a,'v2','updated',fault=fault)
            restarted=Lab(db.root)
            original=restarted.current(S)
            if fault=='lost-commit':
                assert original=='v2'
            else:
                assert original=='v1'
                assert attempt(restarted.release,a,'A')=='pending'
                assert attempt(restarted.checkout,S,'A')=='pending'
                assert attempt(restarted.appoint,S,'B',restarted.read(S)[0],by_user=True)=='not-released'
                assert attempt(restarted.finish,a,'A','v2','something else')=='wrong-operation'
            before=[len(restarted.items(store,S,'v2')) for store in ('drive','notion')]
            attempt1=attempt(restarted.finish,a,'A','v2','updated')
            if fault.startswith('unknown-'):
                store=fault.split('-')[1]
                assert attempt1=='uncertain-'+store and not restarted.items(store,S,'v2')
                assert restarted.current(S)=='v1'
                assert before==[len(restarted.items(service,S,'v2')) for service in ('drive','notion')]
                # Delayed delivery of the original request, no retransmission by the adapter.
                item=restarted.read(S)[1]['pending']['item']
                restarted.append(store,S,'v2','updated' if store=='drive' else encode(item))
                assert restarted.finish(a,'A','v2','updated')=='committed'
            else:
                assert attempt1==('already-committed' if fault=='lost-commit' else 'committed')
            assert restarted.finish(a,'A','v2','updated')=='already-committed'
            assert restarted.current(S)=='v2'
            assert all(len(restarted.items(store,S,'v2'))==1 for store in ('drive','notion'))
            assert len(restarted.read(S)[1]['history'])==2
            record(fault,first=initial,current_before_recovery=original,restart=attempt1,
                   current_after_recovery='v2',drive_records_added=1,notion_records_added=1)

def delayed():
    with fresh() as db:
        a=db.checkout(S,'A')
        assert submit(db,a,'first','A changes')=='committed'
        old=db.items('notion',S,'first')[0][1]
        db.release(db.checkout(S,'A'),'A')
        db.appoint(S,'B',db.read(S)[0],by_user=True)
        b=db.checkout(S,'B')
        assert submit(db,b,'second','B changes')=='committed'
        db.append('notion',S,'first',old)
        assert db.items('notion',S)[-1][0]=='first' and db.current(S)=='second'
        assert attempt(db.checkout,S,'B')=='duplicate-notion'
        record('late-remote-replay',last_arrival='first',current='second',next_checkout='duplicate-notion')

    with fresh() as db:
        a=db.checkout(S,'A')
        assert submit(db,a,'first','A changes')=='committed'
        assert submit(db,db.checkout(S,'A'),'second','B changes')=='committed'
        now=db.checkout(S,'A')
        assert attempt(db.reserve,now,'A','another-id','A changes')=='previous-content'
        record('relabel-exact-old-body',decision='previous-content',current=db.current(S))
        # Deliberate limit: the adapter has no semantic oracle for newly asserted content.
        assert submit(db,now,'fresh-key','A changes with different formatting')=='committed'
        record('semantic-negative-control',decision='accepted-with-current-base',
               warning='A writer can submit reworded, obsolete facts as new content.')

def failures():
    for store in ('drive','notion'):
        for mode in ('drift','missing','duplicate','foreign'):
            with fresh() as db:
                a=db.checkout(S,'A')
                with db.connection(store) as con:
                    if mode=='drift':con.execute("UPDATE items SET body='external-edit'")
                    if mode=='missing':con.execute('DELETE FROM items')
                    if mode=='duplicate':con.execute('INSERT INTO items SELECT * FROM items')
                    if mode=='foreign':con.execute("INSERT INTO items VALUES(?, 'external','untracked')",(encode(S),))
                code=attempt(db.reserve,a,'A','next','new')
                assert code==mode+'-'+store and db.current(S)=='v1'
                assert not db.items('drive',S,'next') and not db.items('notion',S,'next')
                record('external-'+mode+'-'+store,decision=code,current='v1')
    with fresh() as db:
        a=db.checkout(S,'A')
        assert submit(db,a,'next','new',fault='after-drive')=='paused'
        with db.connection('drive') as con:
            con.execute("UPDATE items SET body='changed' WHERE operation='next'")
        assert attempt(db.finish,a,'A','next','new')=='drift-drive'
        assert db.current(S)=='v1' and not db.items('notion',S,'next')
        record('edited-between-stores',decision='drift-drive',current='v1',notion_writes=0)
    with fresh() as db:
        a=db.checkout(S,'A')
        db.reserve(a,'A','next','new')
        original=db.items
        def unavailable(store,scope,op=None):
            if store=='notion':raise OSError('simulated outage')
            return original(store,scope,op)
        db.items=unavailable
        try:db.finish(a,'A','next','new')
        except OSError:pass
        else:raise AssertionError
        assert db.current(S)=='v1' and db.read(S)[1]['pending']
        assert Lab(db.root).finish(a,'A','next','new')=='committed'
        record('service-unavailable',during='v1',after_verified_recovery='next')

def independence():
    with fresh() as db:
        a=db.checkout(S,'A')
        db.reserve(a,'A','same','new')
        for scope in OTHER:
            db.seed(scope,'B')
            assert submit(db,db.checkout(scope,'B'),'same','different')=='committed'
            assert db.current(scope)=='same'
        assert db.current(S)=='v1' and not db.items('notion',S,'same')
        record('different-period-report-workspace',independent_saves=len(OTHER),pending_scope_current='v1')

def cas_only():
    # A conditional update also rejects a stale request sent directly to the authority.
    with fresh() as db:
        rev,s=db.read(S)
        snap=db.checkout(S,'A')
        assert submit(db,snap,'v2','newer')=='committed'
        assert attempt(db.cas,S,rev,s)=='stale-revision' and db.current(S)=='v2'
        record('late-authority-request',decision='stale-revision',current='v2')
        # Deliberate bypass control: a direct, unrestricted authority writer defeats protection.
        with db.connection('authority') as con:
            con.execute('UPDATE state SET body=? WHERE scope=?',(encode(s),encode(S)))
        assert db.current(S)=='v1'
        record('unrestricted-write-negative-control',current='v1',warning='Direct authority write rolled back the head.')

def main():
    os.umask(0o077)
    if not __debug__:raise RuntimeError('Assertions required')
    legacy()
    handoff()
    parallel()
    duplicate_race()
    recovery()
    delayed()
    failures()
    independence()
    cas_only()
    assert len({r['case'] for r in results})==len(results)
    Path(sys.argv[1]).write_text(json.dumps(results,indent=2)+'\n')
    print('verified',len(results),'scenarios including negative controls')

if __name__=='__main__':main()

"""Two ephemeral Codex threads, one isolated app server, one trusted test driver."""
from dataclasses import asdict
import json
from runner import Lab as Server,root,lab,ch,config
from coordinator import Lab
from adapter import scope
import multi_test as model

def setup():
    def conf(trust=''):
        config(model.srv.server_port,trust+f'\n[mcp_servers.lab]\ncommand="/usr/bin/python3"\nargs=["-B","{root}/adapter.py"]\ndefault_tools_approval_mode="approve"\n')
    conf()
    cmd='/usr/bin/python3 -B '+str(root/'adapter.py')+' pre'
    fp=ch/'hooks.json'
    fp.write_text(json.dumps({'hooks':{'PreToolUse':[dict(matcher='^mcp__lab__save$',hooks=[
        dict(type='command',command=cmd,statusMessage='Checks lab thread',timeout=6,onFailure='block')])]}}))
    a=Server()
    try:h,=a.hooks()['data'][0]['hooks']
    finally:a.close()
    assert h['command']==cmd and h['sourcePath']==str(fp)
    conf('\n[hooks.state."'+h['key']+'"]\nenabled = true\ntrusted_hash = "'+h['currentHash']+'"\n')
    a=Server()
    h,=a.hooks()['data'][0]['hooks']
    assert h['trustStatus']=='trusted'
    return a

def thread():
    a.send('thread/start',dict(cwd=str(lab),ephemeral=True),3)
    return a.wait(3)['thread']['id']

def bind(actor,key,body):
    drafts[key]=dict(snapshot=asdict(db.checkout(scope,actor)),body=body)
    (root/'drafts').write_text(json.dumps(drafts))

def turn(actor,key,expected,head):
    model.req=[]
    model.script=['text(await tools.mcp__lab__save('+json.dumps(dict(op=key))+'))']
    model.final='DONE'
    a.send('turn/start',dict(threadId=actor,input=[dict(type='text',text='Attempt lab save',text_elements=[])]),4)
    while True:
        r=a.get()
        if r.get('method')=='turn/completed':
            assert r['params']['turn']['status']=='completed'
            break
        if 'id' in r and 'method' in r:raise RuntimeError('unexpected RPC request')
    calls=model.lines('calls')
    assert len(calls)==len(rows)+1 and calls[-1]==expected and len(model.req)==2
    assert db.current(scope)==head
    rows.append(dict(chat='A' if actor==first else 'B',operation=key,outcome=expected,current=head))

db=Lab(root)
db.initialize()
a=setup()
try:
    first=thread()
    second=thread()
    assert first!=second
    db.seed(scope,first)
    drafts={}
    rows=[]
    bind(first,'draft-a','older')
    turn(second,'draft-a','writer-revoked','v1')
    db.release(db.checkout(scope,first),first)
    db.appoint(scope,second,db.read(scope)[0],by_user=True)
    bind(second,'draft-b','newer')
    bind(second,'stale-b','older from B')
    turn(second,'draft-b','committed','draft-b')
    turn(first,'draft-a','writer-revoked','draft-b')
    turn(second,'stale-b','stale-base','draft-b')
    turn(second,'draft-a','writer-revoked','draft-b')
    db.release(db.checkout(scope,second),second)
    db.appoint(scope,first,db.read(scope)[0],by_user=True)
    turn(first,'draft-a','writer-revoked','draft-b')
    bind(first,'fresh-a','latest')
    turn(first,'fresh-a','committed','fresh-a')
    for store in ('drive','notion'):
        assert [x[0] for x in db.items(store,scope)]==['v1','draft-b','fresh-a']
    (root/'summary').write_text(json.dumps(rows,indent=2))
finally:
    a.close()
    model.srv.shutdown()

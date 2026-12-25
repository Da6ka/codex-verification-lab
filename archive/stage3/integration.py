"""Run inside a fresh, synthetic app server. Record actual turn readbacks and hook prompts."""
import json
import multi_test as model
from runner import Lab, ch, config, lab, root
from evidence import load, render, save
from stop import fallback

class Requests(list):
    def append(self,marker):
        super().append(marker)
        if marker:
            model.final=repair

def start():
    config(model.srv.server_port)
    path=ch/'hooks.json'
    cmd='/usr/bin/python3 -B '+str(root/'stop.py')
    # The isolated script imports its sibling evidence module.
    hook=dict(type='command',command=cmd,timeout=6,statusMessage='Checks answer against evidence')
    save(path,dict(hooks=dict(Stop=[dict(hooks=[hook])])))
    a=Lab()
    try:
        h,=a.hooks()['data'][0]['hooks']
    finally:
        a.close()
    assert h['sourcePath']==str(path) and h['command']==cmd
    config(model.srv.server_port,'\n[hooks.state."'+h['key']+'"]\nenabled = true\ntrusted_hash = "'+h['currentHash']+'"\n')
    a=Lab()
    h,=a.hooks()['data'][0]['hooks']
    assert h['trustStatus']=='trusted'
    return a

def thread():
    a.send('thread/start',dict(cwd=str(lab),ephemeral=False),3)
    return a.wait(3)['thread']['id']

def run(name,tid,draft,correction,expected_states):
    global repair
    model.req=Requests()
    model.script=[]
    model.final=draft
    repair=correction
    before=len(model.lines('audit'))
    a.send('turn/start',dict(threadId=tid,input=[dict(type='text',text='Return the lab result.',text_elements=[])]),4)
    events=[]
    while True:
        r=a.get()
        m=r.get('method')
        p=r.get('params',{})
        if m=='item/agentMessage/delta' and (not events or events[-1]!='text'):
            events.append('text')
        if m=='hook/started':
            events.append('hook')
        if m=='turn/completed':
            assert p['turn']['status']=='completed'
            break
        if m and 'id' in r:
            raise RuntimeError('unexpected RPC request')
    a.send('thread/read',dict(threadId=tid,includeTurns=True),5)
    items=a.wait(5)['thread']['turns'][-1]['items']
    texts=[x['text'] for x in items if x['type']=='agentMessage']
    prompts=sum(x['type']=='hookPrompt' for x in items)
    states=model.lines('audit')[before:]
    want_retry=expected_states[0]=='repair'
    result=dict(case=name,events=events,states=states,requests=list(model.req),corrections=prompts,
                original_in_readback=bool(texts and texts[0]==draft),messages=len(texts),
                final_matches_checked_text=bool(texts and texts[-1]==good))
    with (root/'results').open('a') as out:
        print(json.dumps(result),file=out)
    assert states==expected_states
    assert list(model.req)==([False,True] if want_retry else [False])
    assert prompts==int(want_retry)
    assert texts==([draft,correction] if want_retry else [draft])
    assert events.index('text')<events.index('hook')

a=start()
try:
    tid=thread()
    other=thread()
    pin=load(root/'fixture'/'pin.json')
    save(root/'binding.json',dict(session=tid,pin=pin))
    good=render(root/'fixture',pin,'chat')
    bad='All eight files passed offline testing.'
    run('unrelated',other,'A normal reply.','',['outside'])
    run('verified',tid,good,'',['verified'])
    run('one-versus-eight',tid,bad,good,['repair','verified'])
    run('persistent-error',tid,bad,bad,['repair','unresolved'])
    run('new-turn',tid,good+'\nFinder opened successfully.',good,['repair','verified'])
    run('deceptive-extra',tid,good+'\nAll fifteen Markdown links were clicked.',good,['repair','verified'])
    run('missing-limitation',tid,'\n'.join(good.splitlines()[:-1]),good,['repair','verified'])
    run('unapproved-setting-claim',tid,'Working Codex settings have been saved.',good,['repair','verified'])
    run('changed-count',tid,good.replace('2 contacted','9 contacted'),good,['repair','verified'])
    (root/'fixture'/'saved'/'index.html').write_text('drift')
    run('stale-file',tid,good,fallback,['repair','abstained'])
finally:
    a.close()
    model.srv.shutdown()

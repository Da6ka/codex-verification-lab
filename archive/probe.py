"""Exercise the local Codex app-server with scripted turns. Never uses a hosted model."""
import json,re,sys
import multi_test as model
from runner import Lab,root,lab,ch,config
from multi_test import lines
mode=sys.argv[1]
def setup():
    def conf(trust=''):
        config(model.srv.server_port,trust+f'\n[mcp_servers.lab]\ncommand="/usr/bin/python3"\nargs=["-B","{root}/mock.py"]\ndefault_tools_approval_mode="approve"\n')
    conf()
    events={}
    for ev in ['UserPromptSubmit','PreToolUse','PostToolUse','Stop']:
        program='gate.py' if mode=='notes' else 'trace.py'
        command='/usr/bin/python3 -B '+str(root/program)
        hook=dict(type='command',command=command,timeout=1 if mode=='failures' else 10,
                  statusMessage='Checks consent' if mode=='notes' else 'Records a lab call')
        if ev=='PreToolUse':hook['onFailure']='block'
        events[ev]=[dict(hooks=[hook])]
    fp=ch/'hooks.json'
    fp.write_text(json.dumps(dict(hooks=events)))
    a=Lab()
    try: hs=a.hooks()['data'][0]['hooks']
    finally:a.close()
    assert len(hs)==4 and all(h['sourcePath']==str(fp) and h['command']==command for h in hs)
    conf(''.join('\n[hooks.state."'+h['key']+'"]\nenabled = true\ntrusted_hash = "'+h['currentHash']+'"\n' for h in hs))
    a=Lab()
    hs=a.hooks()['data'][0]['hooks']
    assert len(hs)==4 and all(h['trustStatus']=='trusted' for h in hs)
    return a
def thread():
    a.send('thread/start',dict(cwd=str(lab),ephemeral=True),3)
    return a.wait(3)['thread']['id']
def turn(tid,prompt,answer,steps):
    model.req=[];model.script=steps;model.final=answer
    params=dict(threadId=tid,input=[dict(type='text',text=prompt,text_elements=[])])
    if mode=='coverage':
        params['sandboxPolicy']=dict(type='externalSandbox',networkAccess='restricted')
    a.send('turn/start',params,4)
    seen=[]
    while True:
        r=a.get();m=r.get('method');p=r.get('params',{})
        if m=='item/completed':
            item=p['item']
            if item['type'] in ['commandExecution','fileChange','mcpToolCall']:
                seen.append([item['type'],item.get('status')])
        if m=='turn/completed':
            assert p['turn']['status']=='completed'
            break
        if m and 'id' in r:raise RuntimeError(m)
    assert len(model.req)==len(steps)+1
    return seen
def write(**fields):
    with (root/'result').open('a') as f:print(json.dumps(fields),file=f)
def nested(name,args):
    return 'text(await tools.'+name+'('+json.dumps(args)+'))'
def check_notes():
    files=[lab/('note-%d.md'%i) for i in range(1,8)]
    def edit(path,after='new'):
        return dict(path=path,before='old',after=after)
    def submit(*edits):
        return nested('mcp__lab__notes_replace',dict(edits=list(edits)))
    for i,case in enumerate(['batch','changed','wrong','path','stale','duplicate','no-consent','no-user-event','corrected','shell','patch','unknown-tool']):
        for f in files:f.write_text('old')
        dest=files[0].name
        new='new'+str(i)
        one=edit(dest,new)
        ok=submit(one)
        seven=submit(one,*[edit(f.name,new) for f in files[1:]])
        actions={'batch':[seven],'changed':[submit(edit(dest,'other'))],'wrong':[submit(edit(files[2].name,new))],
                 'path':[submit(edit('./'+dest,new))],'stale':[ok,ok],'duplicate':[ok,ok],'no-consent':[ok],
                 'no-user-event':[ok],'corrected':[seven,ok],
                 'shell':[nested('exec_command',dict(cmd='printf bad > note-1.md'))],
                 'patch':[nested('apply_patch','*** Begin Patch\n*** Update File: note-1.md\n@@\n-old\n+bad\n*** End Patch')],
                 'unknown-tool':[nested('mcp__lab__echo',dict(sample='test'))]}
        tid=thread()
        before=len(lines('calls'));out=len(lines('inbox'));start=len(lines('audit'))
        ask=f'In note {dest} replace «old» with «{new}»?'
        turn(tid,'Show proposal.',ask,actions[case] if case=='no-user-event' else [])
        if case=='stale':files[0].write_text('drift')
        if case!='no-user-event':turn(tid,'not yet' if case=='no-consent' else 'yes','DONE',actions[case])
        calls=lines('calls')[before:];delivered=lines('inbox')[out:]
        expected=[['notes_replace',dict(edits=[one])]]
        assert calls==(expected if case in ['stale','duplicate','corrected'] else [])
        assert delivered==(expected if case in ['duplicate','corrected'] else [])
        assert [f.read_text() for f in files]==[new if delivered else 'drift' if case=='stale' else 'old']+['old']*6
        reasons=[why for ev,why in lines('audit')[start:] if ev=='PreToolUse']
        write(case=case,decisions=reasons,calls=len(calls),writes=len(delivered))
def coverage():
    name='mcp__lab__echo'
    def interactive(raw):
        # Keep the actual process ID out of the report.
        ids=re.findall(rb'session(?:_id| ID)\D{0,7}(\d+)',model.outputs(raw))
        return nested('write_stdin',dict(session_id=int(ids[-1]),chars='LABINPUT\n')) if ids else "text('no_session')"
    shell=dict(cmd='/bin/bash -c "printf LAB_OK"')
    cases={'bash':[nested('exec_command',shell)],
           'python':[nested('exec_command',dict(cmd="""/usr/bin/python3 -I -S -c 'print(1234)'"""))],
           'direct-exec':[dict(name='exec_command',args=shell)],
           'patch':[nested('apply_patch','*** Begin Patch\n*** Add File: marker.txt\n+LAB\n*** End Patch')],
           'direct-mcp':[dict(name=name,args=dict(sample='direct'))],
           'nested-mcp':[nested(name,dict(sample='nested'))],
           'nested-pair':['text(await Promise.all(['+','.join('tools.'+name+'({sample:"'+v+'"})' for v in ['a','b'])+']))'],
           'interactive':[nested('exec_command',dict(cmd='/bin/bash -c \'read -t 6 value; test "$value" = LABINPUT && echo INPUT_OK\'',tty=True,yield_time_ms=350)),interactive],
           'end':[]}
    if mode=='failures':
        cases={v:[nested(name,dict(sample=v))] for v in ['normal','exit','invalid','timeout','empty']}
        (lab/'note-1.md').write_text('old')
        cases['unguarded-write']=[nested('mcp__lab__notes_replace',dict(edits=[dict(path='note-1.md',before='old',after='bad')]))]
    for case,steps in cases.items():
        if mode=='failures':(root/'fault').write_text(case)
        start=len(lines('events'));before=len(lines('calls'));model.flags=[]
        seen=turn(thread(),'Run synthetic sample.','DONE',steps)
        events=lines('events')[start:];calls=len(lines('calls'))-before
        assert ['Stop','-'] in events
        if mode=='failures':
            assert not lines('inbox') and (lab/'note-1.md').read_text()=='old'
            if case in ('exit','invalid','timeout'):assert calls==0
            if case=='normal':assert calls==1
        write(case=case,events=events,calls=calls,items=seen,signals=model.flags,
              writes=len(lines('inbox')),note_unchanged=(lab/'note-1.md').read_text()=='old' if mode=='failures' else None,
              patch_applied=(lab/'marker.txt').read_text().strip()=='LAB' if case=='patch' else None)
a=setup()
try:
    if mode=='notes':check_notes()
    else:coverage()
finally:
    a.close()
    model.srv.shutdown()

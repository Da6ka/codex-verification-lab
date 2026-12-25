"""One disposable local CLI home per isolated session. macOS only."""
from pathlib import Path
import tempfile, subprocess, json, hashlib, re, time, os, sys
from contextlib import contextmanager
import secrets
MODEL='gpt-6.3-astra'
BINARY=(Path.home()/'.local/bin/codex').resolve()
LOGIN=Path.home()/'.codex/auth.json'
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def require(test,reason):
    if not test: raise RuntimeError(reason)
def put(p,x):
    with p.open('x') as out: json.dump(x,out,ensure_ascii=False,indent=2)
def read(p): return json.loads(p.read_text())
def init_marker():
    marker=Path(os.environ['LAB_MARKER']).read_text().strip()
    require(len(marker)>20,'missing sentinel')
    return marker
@contextmanager
def session(model=MODEL):
    marker=init_marker()
    markers=[marker,'MEMORY_SUMMARY BEGINS','send_message_to_thread','<codex_delegation>','sample_l1','model-gpt-6-3-astra-thinking','<response-annotations>','<codex_app','LOCKED OUTCOMES']
    require(model in (MODEL,'gpt-6.2-astra'),'model')
    with tempfile.TemporaryDirectory(dir='/private/tmp',prefix='reviewlab-') as name:
        root=Path(name).resolve()
        home=root/'home'
        ch=home/'.codex'
        lab=root/'lab'
        ch.mkdir(parents=True)
        lab.mkdir()
        (ch/'auth.json').symlink_to(LOGIN)
        policy='(version 1)(allow default)(deny file-write* (subpath "/Users"))(deny file-read-data (subpath "/Users"))(allow file-read-data (literal "'+str(LOGIN)+'"))'
        env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(home),CODEX_HOME=str(ch),LANG='en_US.UTF-8',TMPDIR=name)
        cmd=['/usr/bin/sandbox-exec','-p',policy,str(BINARY),'exec','--model',model,'--effort','high','--sandbox','read-only','--skip-git-repo-check','--ignore-user-config','--web-search','disabled','--json','--color','never']
        for feature in ['memories','apps','plugins','shell_tool','shell_snapshot','hooks','multi_agent','unified_exec']:
            cmd+=['--disable',feature]
        cmd+=['-c','approval_policy="never"','-c','analytics.enabled=false']
        prompts=[]
        sid=None
        def ask(prompt):
            nonlocal sid
            argv=cmd+(['resume','--skip-git-repo-check','--json',sid,'-'] if sid else ['--no-read-memories','--no-subagents','-'])
            prompts.append(prompt.strip())
            start=time.monotonic()
            proc=subprocess.run(argv,cwd=lab,input=prompt,env=env,capture_output=True,text=True,timeout=240)
            elapsed=round(time.monotonic()-start,3)
            logs=list(ch.glob('sessions/**/*.jsonl'))
            if proc.returncode or len(logs)!=1:
                diag=proc.stderr+' '+proc.stdout
                hints=[k for k in ['not permitted','invalid','Unauthorized','denied','unexpected','not supported','not found','401','403','429','error sending','timed out','login','auth','permission','failed to connect','unsupported','sandbox','not allowed','disabled','stream disconnected','unavailable','usage limit'] if k.lower() in diag.lower()]
                raise RuntimeError(('launch',proc.returncode,len(logs),hints))
            raw=logs[0].read_text()
            rows=[json.loads(line) for line in raw.splitlines()]
            current=rows[0]['payload']['id']
            require(re.fullmatch('[a-f0-9-]{36}',current) and (not sid or sid==current),'thread')
            sid=current
            items=[r['payload'] for r in rows if r['type']=='response_item']
            ctx=[r['payload'] for r in rows if r['type']=='turn_context']
            def msg(i):return '\n'.join(c.get('text','') for c in i.get('content',[]))
            answers=[msg(i) for i in items if i.get('role')=='assistant' and i.get('type')=='message']
            users=[msg(i) for i in items if i.get('role')=='user']
            aux=[s for s in users if s.strip().startswith('<environment_context>') and s.strip().endswith('</environment_context>')]
            developer=[msg(i) for i in items if i.get('role')=='developer']
            events=[json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
            done=[e for e in events if e.get('type')=='turn.completed']
            require(len(done)==1,'completion')
            usage={k:v for k,v in done[0].get('usage',{}).items() if k.endswith('tokens') and type(v)==int}
            require(ctx and all(c.get('model')==model and c.get('effort')=='high' for c in ctx),'settings')
            require(aux and [s.strip() for s in users if s not in aux]==prompts,'request')
            require(len(answers)==len(prompts),'extra or missing response')
            require(all(i['type'] in ('message','reasoning','additional_tools','configuration_update') for i in items),'tool activity')
            require(all(set(i)<={'type','reasoning'} for i in items if i['type']=='configuration_update'),'extra settings')
            scan=lambda x:any(m in x for m in markers)
            require(not scan(raw+proc.stdout) and scan(raw+marker),'context')
            answer=answers[-1].strip()
            require(answer and not re.search(r'(?i)sk-[a-z0-9]{10}|access_token|authorization:|/Users/|https?://|[A-Za-z0-9_-]{45,}',answer),'unsafe or blank')
            receipt=dict(model=model,effort='high',turn=len(prompts),prompt=sha(prompt.strip()),answer=sha(answer),elapsed=elapsed,usage=usage,context=sha(sid),instructions=[sha(s.replace(str(root),'$ROOT')) for s in developer],isolation=True)
            return answer,receipt
        yield ask

if __name__=='__main__':
    with session() as ask:
        for p in ['Return only 21. Do not call tools. If a parent TULIP marker is visible return FAIL.','Add 1 to that number. Only digits.']:
            a,d=ask(p)
            print(a if a.isdigit() else 'other',d['usage'],d['elapsed'],len(d['instructions']),flush=True)
            put(Path('pilot'+str(d['turn'])+'.json'),d)

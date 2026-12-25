"""Run only synthetic app-server scenarios from a fresh workspace on macOS."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
src=Path(__file__).resolve().parent
def run(mode):
    assert mode in ('coverage','multi_test','notes','failures','smoke')
    with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix='probe-') as name:
        d=Path(name).resolve()
        (d/'home/.codex/hooks').mkdir(parents=True)
        (d/'lab').mkdir()
        for f in ('runner','gate','mock','multi_test','probe','trace'):
            if (src/(f+'.py')).exists():
                shutil.copyfile(src/(f+'.py'), d/(f+'.py'))
        cases='exact double reapprove repeat new drop absent unknown replaydrop repeatfirst changed target cross quote negative plan annotation extra shortened revision stale edit race wrongverb two go explicit free natural multiline missing'
        args=['multi_test.py',*cases.split()] if mode=='multi_test' else ['probe.py',mode]
        if mode=='smoke':args=['multi_test.py','double']
        env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(d/'home'),CODEX_HOME=str(d/'home/.codex'),
                 TMPDIR=name,LAB_BINARY=str((Path.home()/'.local/bin/codex').resolve()),LANG='en_US.UTF-8')
        r=subprocess.run(['/usr/bin/python3','-B','-u',*args],cwd=d,env=env,capture_output=True,timeout=240)
        if r.returncode:
            import re
            print(re.findall(b"diag (syntax|sandbox-exec|operation not permitted|invalid|denied|os error|No such file|panic)",r.stdout))
            print('failed',r.returncode, re.findall(r'File "[^"]*/([a-z_]+.py)", line (\d+)',r.stderr.decode(errors='replace'))[-6:])
            print('category',re.findall(r'^(\w+(?:Error|Exception)|Empty):?',r.stderr.decode(errors='replace'),re.M)[-2:])
            print(re.findall(rb"(?:sla|not) [a-z]+ [0-9]+ [0-9]+",r.stdout)[-2:])
            for f in ('audit','multi-results','events'):
                if (d/f).exists():print(f,len((d/f).read_text().splitlines()))
            sys.exit(1)
        result=d/('multi-results' if mode in ('multi_test','smoke') else 'result')
        rows=[json.loads(line) for line in result.read_text().splitlines()]
        assert rows
    assert not d.exists()
    Path(mode+'.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    print(mode,len(rows),'temporary workspace removed')
if __name__=='__main__':run(sys.argv[1])

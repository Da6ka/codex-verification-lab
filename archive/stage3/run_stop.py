"""Reuse the adjacent runner and scripted HTTP endpoint only in a temporary HOME."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
src=Path(__file__).resolve().parent
fixture=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix='probe-') as name:
    root=Path(name).resolve()
    for path in (src.parent/'runner.py',src.parent/'multi_test.py',src/'stop.py',src/'integration.py',src/'evidence.py'):
        shutil.copyfile(path,root/path.name)
    # Ignore older correction prompts in a multi-turn transcript. Only adjust the disposable copy.
    endpoint=root/'multi_test.py'
    old="marker=b'LAB_DENIED' in raw"
    assert endpoint.read_text().count(old)==1
    endpoint.write_text(endpoint.read_text().replace(old,
        "marker=b'LAB_DENIED' in json.dumps(json.loads(raw)['input'][-1]).encode()"))
    (root/'home/.codex').mkdir(parents=True)
    (root/'lab').mkdir()
    shutil.copytree(fixture,root/'fixture')
    env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(root/'home'),CODEX_HOME=str(root/'home/.codex'),
             TMPDIR=name,LAB_BINARY=str((Path.home()/'.local/bin/codex').resolve()),LANG='en_US.UTF-8')
    r=subprocess.run(['/usr/bin/python3','-B','integration.py'],env=env,cwd=root,capture_output=True,timeout=110)
    rows=[json.loads(s) for s in (root/'results').read_text().splitlines()] if (root/'results').exists() else []
    if r.returncode:
        print('failed',r.returncode,re.findall(rb'File "[^"]*/([a-z_]+.py)", line (\d+)',r.stderr)[-5:])
        print('category',re.findall(rb'^(\w+(?:Error|Exception)|Empty):?',r.stderr,re.M)[-2:])
        print('completed',len(rows),rows[-1:] if rows else [])
        sys.exit(1)
assert not root.exists() and len(rows)==10
Path('integration.json').write_text(json.dumps(rows,indent=2)+'\n')
for row in rows:
    print(row['case'],row['states'],row['corrections'],row['messages'])

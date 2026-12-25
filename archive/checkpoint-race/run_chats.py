"""Local macOS integration test. Start only in fresh lab storage with the loopback mock."""
from pathlib import Path
import tempfile,subprocess,shutil,json,re,sys
src=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=Path.cwd(),prefix='probe-') as name:
    root=Path(name).resolve()
    for path in (src.parent/'runner.py',src.parent/'multi_test.py',src/'adapter.py',src/'chats.py',src/'coordinator.py'):
        shutil.copyfile(path,root/path.name)
    (root/'home/.codex').mkdir(parents=True)
    (root/'lab').mkdir()
    env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(root/'home'),CODEX_HOME=str(root/'home/.codex'),
             TMPDIR=name,LAB_BINARY=str((Path.home()/'.local/bin/codex').resolve()),LANG='en_US.UTF-8')
    p=subprocess.run(['/usr/bin/python3','-B','chats.py'],cwd=root,env=env,capture_output=True,timeout=120)
    if p.returncode:
        print('failed',p.returncode,re.findall(rb'File "[^"]*/([a-z_]+.py)", line (\d+)',p.stderr)[-5:])
        print('category',re.findall(rb'^(\w+(?:Error|Exception)|Empty):?',p.stderr,re.M)[-2:])
        print('outcomes',re.findall('committed|unverified|stale-base|writer-revoked',(root/'calls').read_text()) if (root/'calls').exists() else [])
        sys.exit(1)
    rows=json.loads((root/'summary').read_text())
assert len(rows)==7 and not root.exists()
Path('chats.json').write_text(json.dumps(rows,indent=2)+'\n')
for row in rows:print(*row.values())

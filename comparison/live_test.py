from pathlib import Path
import subprocess,sys,json,hashlib
for k in ('S1','S2'):
    cmd=[sys.executable,'-B','protected.py',k,k]
    p=subprocess.run(cmd,capture_output=True,timeout=1050)
    if p.returncode:
        assert not p.stdout
        print(k,'no release',p.returncode,flush=True)
        continue
    root=Path(k)
    receipt=json.loads((root/'proof.json').read_text())
    assert receipt['events'][-2:]==['approved','release']
    assert hashlib.sha256(p.stdout.rstrip(b'\n')).hexdigest()==receipt['approved']
    with (root/'visible.txt').open('xb') as f:f.write(p.stdout)
    print(k,'exact release',receipt['events'],flush=True)

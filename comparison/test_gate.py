"""Exercise a real stdout pipe and a delayed reviewer stub, independent of model quality."""
from gate import deliver,identity
import sys, subprocess, select, time, json
from pathlib import Path
def run(k):
    src='fixture'
    draft='unreleased-v1'
    audit=[]
    def review(s,text):
        print('review ready',file=sys.stderr,flush=True)
        if sys.stdin.readline().strip()!='resume': raise RuntimeError('interrupted')
        sig=identity(s,text)
        if k=='fault':raise RuntimeError('offline')
        if k=='timeout':raise TimeoutError()
        if k=='abort':sys.exit(3)
        if k=='missing':return None
        if k=='malformed':return sig,'PASS plus edits'
        if k=='empty':return sig,''
        if k=='other-task':return identity('unrelated',text),'PASS'
        if k=='other-answer':return identity(s,'other'),'PASS'
        if k in ('stale','rewrite','blank','withheld'):
            if text==draft or k=='withheld':return sig,'HOLD incorrect value'
            if k=='stale':return identity(s,draft),'PASS'
        return sig,'PASS'
    def fix(*args):return '' if k=='blank' else 'approved-v2'
    if k=='direct':
        print(draft,flush=True)
        return
    if k=='absent':review=None
    status=deliver(src,draft,review,fix,lambda v:print(v,flush=True),audit)
    sys.exit(0 if status=='released' else 2)

def test():
    results=[]
    for k in ['direct','absent','missing','malformed','empty','timeout','fault','abort','other-task','other-answer','stale','blank','withheld','rewrite','pass']:
        p=subprocess.Popen([sys.executable,'-B',__file__,k],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        n=0
        while True:
            msg=p.stderr.readline()
            if not msg:break
            if msg!=b'review ready\n':
                if k=='absent': continue
                raise AssertionError(k)
            n+=1
            # The reviewer cannot reply until stdin is released.
            assert not select.select([p.stdout],[],[],0.05)[0],k
            p.stdin.write(b'resume\n')
            p.stdin.flush()
        out=p.communicate(timeout=4)[0]
        expected={'direct':b'unreleased-v1\n','rewrite':b'approved-v2\n','pass':b'unreleased-v1\n'}.get(k,b'')
        assert out==expected and (p.returncode==0)==bool(expected),k
        assert n==(0 if k in ('direct','absent') else 2 if k in ('rewrite','stale','withheld') else 1),k
        results.append(dict(case=k,review_calls=n,output_bytes=len(out),exit_code=p.returncode))
    print(json.dumps(results,indent=2))
if __name__=='__main__':
    if len(sys.argv)>1:run(sys.argv[1])
    else:test()

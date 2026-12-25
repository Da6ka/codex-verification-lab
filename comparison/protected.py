"""Private stdout boundary for a single synthetic CLI reply. Run from this directory."""
from compare import source, critic, revise
from gate import identity, deliver
from isolated import session, require, read, sha, Path, sys, put
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
import os, subprocess
def live(key,folder):
    if key in ('S1','S2'):
        from compare import common
        src=common+'\n'+'\n'.join(read(Path('extra.json'))[key])
    else: src=source(key)
    folder.mkdir()
    events=[]
    visible=[]
    receipts=[]
    def single(prompt):
        with session() as ask:
            answer,d=ask(prompt)
            require(d['instructions']==read(Path('pilot1.json'))['instructions'],'instructions')
            receipts.append(d)
            return answer
    def review(s,text):
        r=single(critic+'\nPACKET\n'+s+'\nDRAFT\n'+text)
        return identity(s,text),r
    def rewrite(s,text,why):
        return single(revise+'\nPACKET\n'+s+'\nDRAFT\n'+text+'\nREVIEW\n'+why)
    draft=single(src)
    events.append('draft-buffered')
    def send(text):
        events.append('release')
        visible.append(text)
    result=deliver(src,draft,review,rewrite,send,events)
    require(result=='released' and len(visible)==1 and len(receipts) in (2,4),'withhold')
    put(folder/'proof.json',dict(events=events,calls=receipts,approved=sha(visible[0])))
    return visible[0]

if __name__=='__main__':
    try:
        # Keep all child output inside the private process until the exact payload is accepted.
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            answer=live(sys.argv[1],Path(sys.argv[2]))
        print(answer)
    except Exception:
        sys.exit(2)

"""Generate new, synthetic, evidence-bound local documents and check their readbacks."""
import sys
from pathlib import Path
from evidence import claims, load, publish_local, render, save

def build(root):
    pin=load(root/'pin.json')
    for kind in ('report','handover'):
        dest=root/(kind+'.md')
        candidate=render(root,pin,kind)
        publish_local(root,pin,kind,candidate,dest)
        assert dest.read_text()==render(root,pin,kind)
    save(root/'claims.json',claims(root,pin))
    assert load(root/'claims.json')==claims(root,pin)
    print('read back',len(claims(root,pin)),'claims per document')
if __name__=='__main__':
    build(Path(sys.argv[1]))

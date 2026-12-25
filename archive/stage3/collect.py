"""Generate synthetic files, collect independent observations and pin a single run."""
import json
import re
import sys
import uuid
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from evidence import document_names, fingerprint, load, save

def fixtures(root):
    root.mkdir()
    original=root/'original'
    saved=root/'saved'
    original.mkdir()
    saved.mkdir()
    for i,name in enumerate(document_names):
        if name.endswith('.html'):
            data='<!doctype html><meta charset="utf-8"><title>Offline lab</title><a href="#checked">Jump</a><p id="checked">Done</p>'
        else:
            data=''.join('[Lab](note-%d.md)\n'%((i+j+1)%7+1) for j in range(3 if i==0 else 2))
        (original/name).write_text(data)
        (saved/name).write_bytes((original/name).read_bytes())
    # This file is a synthetic preference, never a Codex configuration file.
    save(root/'preference.json',dict(show_folder=True))

def browser_check(html):
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(dir=html.parents[2].resolve()) as profile, sync_playwright() as pw:
        binary=Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell'
        browser=pw.chromium.launch(executable_path=str(binary),env={'HOME':profile,'PATH':'/usr/bin:/bin'},headless=True,args=['--disable-background-networking'])
        try:
            ctx=browser.new_context(offline=True)
            page=ctx.new_page()
            errors=[]
            requests=[]
            page.on('pageerror',lambda _:errors.append(1))
            page.on('request',lambda r:requests.append(r.url))
            url=html.resolve().as_uri()
            page.goto(url,timeout=10000)
            opened=page.url==url and page.title()=='Offline lab' and page.evaluate('navigator.onLine') is False
            page.get_by_role('link',name='Jump').click(timeout=5000)
            clicked=page.url==url+'#checked' and page.locator('#checked').inner_text()=='Done'
            return dict(version=browser.version,offline=opened and not errors and all(r==url for r in requests),
                        jumped=clicked,errors=len(errors),other_requests=sum(r!=url for r in requests))
        finally:
            browser.close()

def collect(root):
    fixtures(root)
    checks=[]
    def record(kind,target,passed,**details):
        checks.append(dict(id='E%03d'%(len(checks)+1),kind=kind,target=target,passed=passed,details=details))
    for name in document_names:
        src=root/'original'/name
        dst=root/'saved'/name
        record('found',name,dst.is_file())
        record('equal',name,src.read_bytes()==dst.read_bytes(),original=fingerprint(src),saved=fingerprint(dst))
        if name.endswith('.md'):
            for i,line in enumerate(dst.read_text().splitlines(),1):
                key=name+'#'+str(i)
                match=re.fullmatch(r'\[Lab\]\((note-[1-7]\.md)\)',line)
                record('parsed',key,bool(match))
                if match:
                    record('target',key,(root/'saved'/match[1]).is_file(),file=match[1])
    html=root/'saved'/'index.html'
    version=fingerprint(html)
    test=browser_check(html)
    if fingerprint(html)!=version:
        raise ValueError('HTML changed during test')
    record('offline',html.name,test['offline'],sha256=version,**test)
    record('jump','index.html#checked',test['jumped'],sha256=version)
    record('setting','preference.json',load(root/'preference.json')=={'show_folder':True},key='show_folder',value=True)
    # Carry one successful and one incomplete result from the isolated Stage 2 run.
    source=Path(__file__).resolve().parent.parent/'results'/'validation.json'
    for case in ('valid','capped'):
        row,=[r for r in load(source) if r['case']==case]
        save(root/(case+'.json'),row)
        record('analysis',case,row['status']=='verified-in-scope',status=row['status'],
               limitations=row['limitations'],totals=row['verified_totals'])
    files={str(f.relative_to(root)):fingerprint(f) for f in sorted(root.rglob('*')) if f.is_file()}
    manifest=dict(run=uuid.uuid4().hex,utc=datetime.now(timezone.utc).isoformat(),files=files,checks=checks)
    save(root/'evidence.json',manifest)
    save(root/'pin.json',dict(run=manifest['run'],digest=fingerprint(root/'evidence.json')))
    print('observations',len(checks),'browser',test)
if __name__=='__main__':
    try:collect(Path(sys.argv[1]))
    except Exception as exc:
        print('collector failed',type(exc).__name__, [word for word in ('Operation not permitted','Executable doesn','launch','Timeout','denied','closed','not found','sandbox') if word in str(exc)])
        sys.exit(1)

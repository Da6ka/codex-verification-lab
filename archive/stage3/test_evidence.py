"""Use immutable test expectations. Mutations touch disposable copies only."""
import sys
import tempfile
import shutil
from evidence import checked, claims, fingerprint, load, publish_local, render, save, Path
from stop import check, fallback

def run(root):
    pin=load(root/'pin.json')
    results=[]
    def record(case,observed):
        results.append(dict(case=case,observed=observed))
    def reject(name,operation):
        try:
            operation()
        except (ValueError,FileExistsError):
            record(name,'refused')
            return
        raise AssertionError(name)
    body=checked(root,pin)
    lines=claims(root,pin)
    assert len(body['checks'])==51 and [len(c['evidence']) for c in lines]==[8,8,15,15,1,1,16,1,1,1]
    assert lines[4]['evidence']==['E047'] and lines[5]['evidence']==['E048']
    assert 'seven Markdown files had no browser test' in lines[4]['text']
    assert 'limited-history/r3' in lines[-1]['text'] and 'withheld' in lines[-1]['text']
    record('evidence-types','distinct')
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        dest=Path(temp)
        for kind in ['report','handover']:
            text=render(root,pin,kind)
            path=dest/(kind+'.md')
            publish_local(root,pin,kind,text,path)
            assert path.read_text()==text
            record('save-'+kind,'matched')
            reject('overwrite-'+kind,lambda:publish_local(root,pin,kind,text,path))
            mutations={
                'all-eight':text.replace(lines[4]['text'],'All eight files passed offline testing.'),
                'finder':text.replace(lines[6]['text'],'Finder opened the folder.'),
                'target-click':text.replace(lines[3]['text'],'Fifteen Markdown links were clicked.'),
                'parsed-target':text.replace('[E047]','[E003]'),
                'found-equal':text.replace('[E002,','[E001,'),
                'fake-save':text.replace(lines[7]['text'],'The working Codex profile was updated.'),
                'numbers':text.replace('2 contacted','5 contacted'),
                'missing-limit':text[:text.index('- Synthetic case capped')],
                'extra':text+'All checks passed.\n',
                'untrusted-url':text+'[External redirect](https://example.invalid/fixture)\n',
                'mixed-run':text.replace(pin['run'],'earlier'),
            }
            for label,wrong in mutations.items():
                target=dest/'should-not-exist.md'
                assert text!=wrong
                reject(kind+'-'+label,lambda:publish_local(root,pin,kind,wrong,target))
                assert not target.exists() and path.read_text()==text
        def copy(name):
            return shutil.copytree(root,dest/name)
        for filename in ['saved/index.html','saved/note-4.md','original/note-2.md','preference.json','capped.json','evidence.json']:
            r=copy('mutate-'+filename.replace('/','-'))
            f=r/filename
            f.write_bytes(f.read_bytes()+b' ')
            reject('changed-'+filename,lambda:render(r,pin,'report'))
        r=copy('missing')
        (r/'saved'/'note-3.md').unlink()
        reject('missing-file',lambda:render(r,pin,'handover'))
        r=copy('new')
        (r/'saved'/'other.md').touch()
        reject('scope-expanded',lambda:render(r,pin,'report'))
        reject('cross-run',lambda:render(root,dict(pin,run='other'),'chat'))
        # Even a newly pinned receipt must have consistent types and subject identities.
        for label in ('duplicate','omit','offline-swap','digest-swap','browser-contradiction',
                      'jump-contradiction','fake-totals','fake-setting','wrong-target','wrong-bytes','non-boolean'):
            r=copy(label)
            data=load(r/'evidence.json')
            c=data['checks']
            if label=='duplicate':c.append(dict(c[0],id='E052'))
            if label=='omit':c.pop()
            if label=='offline-swap':c[46]['target']='note-1.md'
            if label=='digest-swap':c[46]['details']['sha256']=data['files']['saved/note-1.md']
            if label=='browser-contradiction':c[46]['details']['errors']=1
            if label=='jump-contradiction':c[47]['passed']=False
            if label=='fake-totals':c[-1]['details']['totals']={'contacted':10}
            if label=='fake-setting':c[48]['details']['key']='other'
            if label=='wrong-target':c[3]['details']['file']='index.html'
            if label=='wrong-bytes':c[1]['details']['saved']='none'
            if label=='non-boolean':c[46]['passed']=1
            save(r/'evidence.json',data)
            new_pin=dict(pin,digest=fingerprint(r/'evidence.json'))
            reject(label,lambda:render(r,new_pin,'chat'))
        r=copy('failed-browser')
        data=load(r/'evidence.json')
        data['checks'][46].update(passed=False)
        data['checks'][46]['details'].update(offline=False,errors=1)
        save(r/'evidence.json',data)
        answer=render(r,dict(pin,digest=fingerprint(r/'evidence.json')),'chat')
        assert 'offline HTML test failed' in answer and 'passed the offline' not in answer
        record('failed-browser','negative result')
        r=copy('fixture')
        save(dest/'binding.json',dict(session='s',pin=pin))
        ev=dict(hook_event_name='Stop',turn_id='t',session_id='s',last_assistant_message='invalid')
        assert check(dest,ev)[0]=='repair' and check(dest,ev)[0]=='unresolved'
        record('duplicate-stop-no-active-flag','one request')
        assert check(dest,dict(ev,turn_id='t2',stop_hook_active=True))[0]=='unresolved'
        record('active-flag','no request')
        (r/'evidence.json').unlink()
        assert check(dest,dict(ev,turn_id='t3',last_assistant_message=fallback))[0]=='abstained'
        record('missing-evidence','abstained')
    return results

if __name__=='__main__':
    results=run(Path(sys.argv[1]))
    save(Path('local.json'),results)
    print('passed',len(results))

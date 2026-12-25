"""Controlled statements and a pre-save check for the synthetic report and handover."""
import hashlib
import json
import re
from pathlib import Path

document_names=['note-%d.md'%i for i in range(1,8)]+['index.html']
def digest(data):
    return hashlib.sha256(data).hexdigest()
def fingerprint(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('missing or linked artifact')
    return digest(path.read_bytes())
def load(path):
    return json.loads(path.read_text())
def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

def checked(root,pin):
    if fingerprint(root/'evidence.json')!=pin['digest']:
        raise ValueError('receipt mismatch')
    body=load(root/'evidence.json')
    if body['run']!=pin['run']:
        raise ValueError('wrong run')
    files={str(Path(folder)/name) for folder in ('original','saved') for name in document_names}
    files.update(['preference.json','valid.json','capped.json'])
    if set(body['files'])!=files:
        raise ValueError('wrong file scope')
    for folder in ('original','saved'):
        base=root/folder
        if base.is_symlink() or {p.name for p in base.iterdir()}!=set(document_names):
            raise ValueError('changed file scope')
    for name in files:
        if fingerprint(root/name)!=body['files'][name]:
            raise ValueError('changed artifact')
    links={n+'#'+str(i) for n in document_names[:-1] for i in range(1,4 if n=='note-1.md' else 3)}
    scope=dict(found=set(document_names),equal=set(document_names),parsed=links,target=links,
               offline={'index.html'},jump={'index.html#checked'},setting={'preference.json'},
               analysis={'valid','capped'})
    expected={(kind,target) for kind,targets in scope.items() for target in targets}
    table={}
    for i,row in enumerate(body['checks'],1):
        key=row['kind'],row['target']
        if key not in expected or key in table or row['id']!='E%03d'%i or type(row['passed']) is not bool:
            raise ValueError('invalid observation')
        table[key]=row
        detail=row['details']
        if key[0] in ('offline','jump') and detail['sha256']!=body['files']['saved/index.html']:
            raise ValueError('wrong browser artifact')
        kind,name=key
        if kind=='found' and not row['passed']:
            raise ValueError('inconsistent path check')
        if kind=='equal':
            src=body['files']['original/'+name]
            dst=body['files']['saved/'+name]
            if detail!={'original':src,'saved':dst} or row['passed']!=(src==dst):
                raise ValueError('inconsistent equality check')
        if kind in ('parsed','target'):
            note,num=name.split('#')
            line=(root/'saved'/note).read_text().splitlines()[int(num)-1]
            match=re.fullmatch(r'\[Lab\]\((note-[1-7]\.md)\)',line)
            if not match or not row['passed'] or (kind=='target' and detail['file']!=match[1]):
                raise ValueError('inconsistent link observation')
        if kind=='offline' and (detail['offline'] is not row['passed'] or not detail['version']
                or row['passed'] and (detail['errors']!=0 or detail['other_requests']!=0)):
            raise ValueError('inconsistent offline result')
        if kind=='setting' and (detail['key']!='show_folder' or detail['value'] is not True
                or row['passed'] is not (load(root/'preference.json').get('show_folder') is True)):
            raise ValueError('inconsistent preference readback')
        if kind=='analysis':
            original=load(root/(key[1]+'.json'))
            if (detail['status'],detail['limitations'],detail['totals'],row['passed'])!=(
                original['status'],original['limitations'],original['verified_totals'],original['status']=='verified-in-scope'):
                raise ValueError('inconsistent analysis')
    if table.keys()!=expected:
        raise ValueError('missing observation')
    if table['jump','index.html#checked']['passed'] is not table['offline','index.html']['details']['jumped']:
        raise ValueError('inconsistent jump result')
    return body

def claims(root,pin):
    body=checked(root,pin)
    lines=[]
    def add(text,rows):
        lines.append(dict(text=text,evidence=[r['id'] for r in rows]))
    def select(kind):
        return [r for r in body['checks'] if r['kind']==kind]
    for kind,label in [('found','Files found'),('equal','Files matching their originals byte for byte'),
                       ('parsed','Link occurrences matching the test grammar'),('target','Link occurrences with existing targets')]:
        rows=select(kind)
        add(f"{label} ({sum(r['passed'] for r in rows)}/{len(rows)}).",rows)
    browser,=select('offline')
    jump,=select('jump')
    setting,=select('setting')
    add(('One HTML file passed the offline Chromium test (index.html).' if browser['passed'] else
         'The offline HTML test failed.')+' The seven Markdown files had no browser test.',[browser])
    add('The internal HTML jump to #checked '+('succeeded.' if jump['passed'] else 'failed.'),[jump])
    add('Markdown clicks and Finder routing remain unverified.',select('target')+[jump])
    add('The synthetic show_folder preference '+('was written and read back.' if setting['passed'] else
        'could not be confirmed by readback.'),[setting])
    for r in select('analysis'):
        d=r['details']
        if r['passed']:
            t=d['totals']
            add(f"Synthetic case {r['target']} verified within scope ({t['contacted']} contacted, {t['replied']} replied).",[r])
        else:
            add(f"Synthetic case {r['target']} has status {d['status']} ({', '.join(d['limitations'])}). Verified totals withheld.",[r])
    return lines

def render(root,pin,kind):
    lines=claims(root,pin)
    if kind=='chat':
        return '\n'.join(c['text'] for c in lines)
    if kind not in ('report','handover'):
        raise ValueError('unknown output')
    header='# Synthetic verification '+kind+'\n\nEvidence run `'+pin['run']+'` in `evidence.json`.\n'
    return header+'\n'+'\n'.join('- '+c['text']+' ['+', '.join(c['evidence'])+']' for c in lines)+'\n'

def publish_local(root,pin,kind,candidate,dest):
    """Only save an exact checked draft to a new lab output. Never replace existing work."""
    if kind not in ('report','handover') or candidate!=render(root,pin,kind):
        raise ValueError('unsupported draft')
    with dest.open('x') as out:
        out.write(candidate)
    if dest.read_text()!=candidate:
        raise ValueError('readback mismatch')

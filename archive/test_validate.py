"""Generate fictional fixtures and mutate one aspect at a time."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from validate import validate

scope=dict(start='2026-01-01T00:00:00Z',end='2026-02-01T00:00:00Z',
           channels=['TG','LI'],vacancies=['BI','PM'],sources={'TG':'tg-index','LI':'li-index'},
           method='first-cold-per-person-v1')

def record(rid, person, role, channel, *events):
    return dict(id=rid,person=person,vacancy=role,channel=channel,kind='conversation',
                history='complete',exhausted=True,limit=None,possible_duplicate=False,
                events=[dict(event=rid+'e'+str(i),direction=direction,at='2026-01-%02dT12:00:00Z'%day,
                             origin='original') for i,(day,direction) in enumerate(events)])

rows=[record('r1','p1','BI','TG',(9,'out'),(10,'in')),
      record('r2','p1','BI','LI',(3,'out')),
      record('r3','p2','PM','TG',(7,'out')),
      record('r4','p3','PM','LI',(8,'in'),(9,'out')),
      record('r5','p2','BI','TG',(1,'in'))]
for i in range(12):
    rows.append(dict(record('x'+str(i),'u'+str(i),'BI','TG'),kind='unrelated',basis='outside-role'))
source=dict(scope=deepcopy(scope),records=rows,exports=[
    dict(vacancy='BI',channel='TG',source='tg-index',status='complete',ids=['r1','r5']+['x'+str(i) for i in range(12)]),
    dict(vacancy='BI',channel='LI',source='li-index',status='complete',ids=['r2']),
    dict(vacancy='PM',channel='TG',source='tg-index',status='complete',ids=['r3']),
    dict(vacancy='PM',channel='LI',source='li-index',status='complete',ids=['r4'])])
def contact(who,channel,event,reply):
    return dict(person=who,channel=channel,first_event=event,replied=reply)
report=dict(scope=deepcopy(scope),decisions=[
    dict(id=r['id'],action='exclude' if r['kind']=='unrelated' else 'include',
         reason=r.get('basis','in-scope'),evidence=r['id']) for r in rows],
    contacts=[contact('p1','LI','r2e0',True),contact('p2','TG','r3e0',False)],
    totals=dict(contacted=2,replied=1,channels=dict(TG=dict(contacted=1,replied=0),LI=dict(contacted=1,replied=1))))

def remove_contact(rep,i):
    c=rep['contacts'].pop(i)
    for x in (rep['totals'],rep['totals']['channels'][c['channel']]):
        x['contacted']-=1
        x['replied']-=int(c['replied'])

def scenario(name):
    src,rep=deepcopy(source),deepcopy(report)
    r=src['records'];d=rep['decisions'];p=src['exports'];t=rep['totals']
    if name=='reorder':
        r.reverse();d.reverse();p.reverse();rep['contacts'].reverse()
    if name=='omit-twelve':del d[-12:]
    if name=='remove-from-both':del d[-12:];del r[-12:]
    if name=='index-exclusion':
        for item in d[-12:]:item.update(reason='positions-88-99',evidence='batch')
    if name=='silent-exclusion':d[2].update(action='exclude',reason='no-reply')
    if name=='missing-role':del p[2:]
    if name=='partial-export':p[1].update(status='limited',reason='rate-limit')
    if name=='missing-source':
        p[3].update(status='unavailable',reason='unavailable',ids=[])
        del r[3];del d[3]
    if name=='wrong-source':p[1]['source']='tg-index'
    if name=='changed-window':rep['scope']['start']='2026-01-02T00:00:00Z'
    if name=='out-of-period':r[2]['events'][0]['at']=scope['end']
    if name=='lost-nonreply':remove_contact(rep,1)
    if name=='lost-reply':remove_contact(rep,0)
    if name=='duplicate':rep['contacts'].append(rep['contacts'][0])
    if name=='duplicate-id':r.append(r[1])
    if name=='duplicate-event':r[2]['events'][0]['event']='r2e0'
    if name=='duplicate-decision':d.append(d[-1])
    if name=='duplicate-index':p[0]['ids'].append('r1')
    if name=='possible-duplicate':r[2]['possible_duplicate']=True;remove_contact(rep,1)
    if name=='incorrect-channel':rep['contacts'][0].update(channel='TG',first_event='r1e0')
    if name=='indirect':r[1]['events'][0]['origin']='quoted-followup';remove_contact(rep,0)
    if name=='indirect-counted':r[1]['events'][0]['origin']='quoted-followup'
    if name=='tied':r[1]['events'][0]['at']=r[0]['events'][0]['at'];remove_contact(rep,0)
    if name=='mislabelled':rep['contacts'][1]['replied']=True
    if name=='total':t['contacted']=3
    if name=='channel-total':t['channels']['TG']['replied']=1
    if name in ('capped','cap-resolved','false-end','wrong-count'):
        history=[dict(event='m'+str(i),direction='out' if i<29 else 'in',
                      at='2026-01-07T12:%02d:00Z'%i,origin='original') for i in range(1,30)]
        r[2].update(limit=28,exhausted=name!='capped',pages=[28],events=history[:28])
        if name=='cap-resolved':
            r[2].update(pages=[28,1],events=history)
            rep['contacts'][1].update(first_event='m1',replied=True)
            t['replied']=2;t['channels']['TG']['replied']=1
        elif name=='wrong-count':r[2]['pages']=[27]
        else:remove_contact(rep,1)
    if name=='positions-88-99':
        for i in range(83):
            rid='extra'+str(i)
            p[0]['ids'].append(rid)
            r.insert(0,dict(record(rid,'extra-person'+str(i),'BI','TG'),kind='unrelated',basis='outside-role'))
            d.insert(0,dict(id=rid,action='exclude',reason='outside-role',evidence=rid))
        assert len(d)==100
        for position in range(88,100):
            d[position].update(reason='batch',evidence='offset')
    if name=='review':d[2].update(action='review',reason='identity');remove_contact(rep,1)
    if name=='history-unavailable':r[2].update(history='unavailable',events=[]);remove_contact(rep,1)
    if name=='malformed':del d[1]['action']
    if name=='empty-history':r[2].update(events=[]);remove_contact(rep,1)
    if name=='inbound-counted':rep['contacts'].append(contact('p3','LI','r4e1',False))
    if name=='second-role':
        r[4]['events'][0].update(direction='out')
        rep['contacts'][1]['first_event']='r5e0'
    return src,rep

cases={
    'valid':'','reorder':'','cap-resolved':'','second-role':'',
    'positions-88-99':'missing-basis','false-end':'?unproven-end','wrong-count':'history-count',
    'omit-twelve':'missing-decision','remove-from-both':'missing-record','index-exclusion':'missing-basis',
    'silent-exclusion':'unjustified-exclusion','missing-role':'missing-export','wrong-source':'wrong-source',
    'changed-window':'scope-mismatch','out-of-period':'outside-window','lost-nonreply':'missing-nonreply',
    'lost-reply':'missing-reply','duplicate':'duplicate-person','duplicate-id':'duplicate-id',
    'duplicate-event':'duplicate-event','duplicate-decision':'duplicate-id','duplicate-index':'duplicate-roster',
    'incorrect-channel':'unsupported-channel','indirect-counted':'unsupported-contact','mislabelled':'wrong-reply',
    'total':'totals-mismatch','channel-total':'totals-mismatch','malformed':'invalid-input',
    'inbound-counted':'unsupported-contact',
    'partial-export':'?limited','missing-source':'?unavailable','possible-duplicate':'?possible-duplicate',
    'indirect':'?indirect-evidence','tied':'?ambiguous-first','capped':'?limited-history',
    'review':'?unresolved','history-unavailable':'?incomplete-history','empty-history':'?empty-history'}
def run(dest):
    dest.mkdir(exist_ok=True)
    outcomes=[]
    for name,code in cases.items():
        src,rep=scenario(name)
        got=validate(scope,src,rep)
        wanted='partial' if code.startswith('?') else 'error' if code else 'verified-in-scope'
        reasons=got['errors']+got['limitations']
        assert got['status']==wanted and (not code or code.lstrip('?') in [s.split('/')[0] for s in reasons]),(name,got)
        if name in ('omit-twelve','index-exclusion','remove-from-both','positions-88-99'):
            assert sum(s.startswith(code+'/') for s in reasons)==12
        if wanted!='verified-in-scope':assert got['verified_totals'] is None
        elif name=='cap-resolved':
            assert got['verified_totals']['replied']==2 and got['verified_totals']['channels']['TG']['replied']==1
        else:assert got['verified_totals']==report['totals']
        outcomes.append(dict(case=name,**got))
        if name in ('valid','capped','lost-nonreply'):
            with tempfile.TemporaryDirectory() as tmp:
                paths=[]
                for filename,content in [('scope',scope),('source',src),('report',rep)]:
                    f=Path(tmp)/(filename+'.json')
                    f.write_text(json.dumps(content,indent=2)+'\n')
                    paths.append(f)
                    if name=='valid':(dest/f.name).write_bytes(f.read_bytes())
                proc=subprocess.run([sys.executable,'-I','-B',Path(__file__).with_name('validate.py'),*paths],capture_output=True)
                assert proc.returncode=={'valid':0,'capped':2,'lost-nonreply':1}[name] and json.loads(proc.stdout)==got
    (dest/'validation.json').write_text(json.dumps(outcomes,indent=2)+'\n')
    print('validated',len(outcomes))
if __name__=='__main__':run(Path(sys.argv[1]))

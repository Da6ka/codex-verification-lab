"""Recompute the evidence ledger offline. This never starts a model."""
from pathlib import Path
import json, statistics, hashlib
from compare import source, selfcheck, critic, revise
from isolated import read, sha, MODEL
from collections import Counter
assert __debug__
for f,h in read(Path('lock.json')).items(): assert sha(Path(f).read_text())==h
grades=read(Path('grades.json'))
mapping=read(Path('mapping.json'))
assert mapping.keys()==grades.keys()
index={(case,a):(name,digest) for name,(case,arms,digest) in mapping.items() for a in arms}
samples={a:[] for a in 'ABC'}
checked=set()
pairs={}
ctx=set()
def check(row,prompt,n):
    assert row['isolation'] and row['model']==MODEL and row['effort']=='high'
    assert row['turn']==n and row['instructions']==read(Path('pilot%d.json'%n))['instructions']
    assert row['prompt']==sha(prompt.strip()) and row['answer']==sha(row['text'])
    assert row['elapsed']>0 and row['usage']['input_tokens']>0 and row['usage']['output_tokens']>0
    if n==1:
        assert row['context'] not in ctx
        ctx.add(row['context'])
for k in read(Path('cases.json')):
    src=source(k)
    rows={p.stem[3:]:read(p) for p in Path('raw').glob(k+'-*.json')}
    first=rows['draft']
    check(first,src,1)
    check(rows['self'],selfcheck,2)
    assert rows['self']['context']==first['context']
    gate=rows['gate']
    rpath=['draft','review1']
    seq=[]
    text=first['text']
    for i in [1,2]:
        seq.append('review-start')
        judge=rows['review'+str(i)]
        check(judge,critic+'\nPACKET\n'+src+'\nDRAFT\n'+text,1)
        if judge['text']=='PASS':
            seq+=['approved','release']
            assert gate['published']==[sha(text)] and gate['status']=='released'
            break
        assert judge['text'].startswith('HOLD ')
        seq.append('held')
        if i==2:
            assert gate['published']==[] and gate['status']=='withheld'
            text=None
            break
        check(rows['revision'],revise+'\nPACKET\n'+src+'\nDRAFT\n'+text+'\nREVIEW\n'+judge['text'],1)
        text=rows['revision']['text']
        rpath+=['revision','review2']
    assert seq==gate['events'] and gate['reviews']==i and set(rows)==set(rpath+['self','gate'])
    pairs[k]={}
    for arm,path,out in [('A',['draft'],first['text']),('B',['draft','self'],rows['self']['text']),('C',rpath,text)]:
        q=None
        if out is not None:
            q,h=index[k,arm]
            assert sha(out)==h
            checked.add(q)
        pairs[k][arm]=q
        samples[arm].append(dict(case=k,grade=q,passed=bool(q and grades[q][0]),withheld=q is None,
              elapsed=round(sum(rows[x]['elapsed'] for x in path),3),
              **{name:sum(rows[x]['usage'][name] for x in path) for name in ['input_tokens','cached_input_tokens','output_tokens']}))
assert set(grades)==checked and len(index)==sum(len(xx[1]) for xx in mapping.values())
for k in ['S1','S2']:
    proof=read(Path(k)/'proof.json')
    assert proof['events']==['draft-buffered','review-start','approved','release']
    assert len(proof['calls'])==2 and all(r['turn']==1 and r['isolation'] for r in proof['calls'])
    assert proof['approved']==proof['calls'][0]['answer']==sha((Path(k)/'visible.txt').read_text().strip())
    assert proof['calls'][1]['answer']==sha('PASS')
    assert proof['calls'][0]['context']!=proof['calls'][1]['context']
stops=read(Path('stop-events.json'))
assert len(stops)==10 and all(r['events'][:2]==['text','hook'] and r['original_in_readback'] for r in stops)
faults=read(Path('gate-results.json'))
assert len(faults)==15 and {r['case'] for r in faults if r['output_bytes']}=={'direct','pass','rewrite'}
totals={}
for a,values in samples.items():
    totals[a]={k:sum(r[k] for r in values) for k in ['passed','withheld','input_tokens','cached_input_tokens','output_tokens']}
    totals[a]['delivered_failures']=len(values)-totals[a]['passed']-totals[a]['withheld']
    totals[a]['median_seconds']=round(statistics.median(r['elapsed'] for r in values),3)
    totals[a]['mean_seconds']=round(statistics.mean(r['elapsed'] for r in values),3)
print(json.dumps(dict(totals=totals,pairs=pairs,samples=samples),indent=2))

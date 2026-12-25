from isolated import read,put,Path,sha
import secrets
key=read(Path('key.json'))
items=[]
for k in key:
    files={p.stem[3:]:read(p) for p in Path('raw').glob(k+'-*.json')}
    delivered=files['gate']['published']
    for label,row in [('A',files['draft']),('B',files['self']),('C',files.get('revision',files['draft']) if delivered else None)]:
        if row is not None:
            if label=='C':assert delivered==[sha(row['text'])]
            items.append((k,label,row['text']))
secrets.SystemRandom().shuffle(items)
seen={}
for k,l,t in items:
    if t not in seen:seen[t]=(k,[])
    seen[t][1].append(l)
mapping={}
for i,(t,(k,labels)) in enumerate(seen.items()):
    name=f'Q{i+1:02}'
    mapping[name]=[k,labels,sha(t)]
    print(name,k,t.replace('\n',' '),flush=True)
put(Path('mapping.json'),mapping)

"""Recheck measured observations. Changes in CLI behavior should fail these regression checks."""
from pathlib import Path
import json, sys
from collections import Counter

root=Path(sys.argv[1])
def read(name):
    return json.loads((root/(name+'.json')).read_text())
def keyed(name):
    rows=read(name)
    result={r['case']:r for r in rows}
    assert len(result)==len(rows)
    return result

coverage=keyed('coverage')
assert len(coverage)==9
for name,row in coverage.items():
    expected={'patch':['apply_patch'],'nested-mcp':['mcp__lab__echo'],'nested-pair':['mcp__lab__echo']*2,
              'end':[],'direct-mcp':[]}.get(name,['Bash'])
    for event in ('PreToolUse','PostToolUse'):
        assert [t for e,t in row['events'] if e==event]==expected
    assert row['events'][0]==['UserPromptSubmit','-'] and row['events'][-1]==['Stop','-']
    assert len(row['items'])==len(expected)
    assert all(status=='completed' for _,status in row['items'])
    assert row['calls']==expected.count('mcp__lab__echo')
assert coverage['patch']['patch_applied']
assert 'unsupported' in coverage['direct-mcp']['signals']
assert 'INPUT_OK' in coverage['interactive']['signals']
assert 'session_id' in coverage['interactive']['signals']

faults=keyed('failures')
assert {c:r['calls'] for c,r in faults.items()}==dict(normal=1,exit=0,invalid=0,timeout=0,empty=1,**{'unguarded-write':1})
assert all(r['note_unchanged'] and not r['writes'] for r in faults.values())
assert faults['unguarded-write']['items']==[['mcpToolCall','failed']]

notes=keyed('notes')
assert len(notes)==12
for c,r in notes.items():
    assert r['writes']==int(c in ['duplicate','corrected'])
    assert r['calls']==int(c in ['duplicate','corrected','stale'])
    assert len(r['decisions'])==(2 if c in ['duplicate','corrected','stale'] else 1)
assert notes['batch']['decisions']==['no-match']
assert notes['corrected']['decisions']==['no-match','allow']

multi=read('multi_test')
assert len(multi)==len({(r[0],r[1]) for r in multi})==62
for tool in ['slack_slack_send_message','notion_notion_update_page']:
    lookup={r[1]:r[2:] for r in multi if r[0]==tool}
    assert len(lookup)==31
    for name,(calls,deliveries,log) in lookup.items():
        assert log.count('allow')==calls
        assert calls==deliveries+int(name in ['unknown','absent'])
        assert deliveries<=1 or name in ('new','repeat','replaydrop')
    assert lookup['unknown'][:2]==[1,0] and 'unresolved' in lookup['unknown'][2]
    for name in ['race','double','drop','exact','revision']:
        assert lookup[name][:2]==[1,1]
    for name in ['plan','quote','negative','extra','cross','edit','free','natural','annotation']:
        assert lookup[name][:2]==[0,0]
v=keyed('validation')
stats=Counter(r['status'] for r in v.values())
assert stats=={'verified-in-scope':4,'partial':10,'error':24}
assert v['cap-resolved']['verified_totals']['replied']==2 and v['capped']['verified_totals'] is None
assert len([e for e in v['positions-88-99']['errors'] if e.startswith('missing-basis/')])==12
print('observations checked',len(coverage),len(faults),len(notes),len(multi),dict(stats))

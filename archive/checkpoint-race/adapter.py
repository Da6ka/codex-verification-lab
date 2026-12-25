"""One disposable local MCP endpoint. Identities come from hook events in a scripted lab."""
from dataclasses import asdict
import json
from pathlib import Path
import sys
from coordinator import Conflict, Lab, Snapshot, encode

root=Path(__file__).resolve().parent
scope=('lab','report-one','2026-01')

def attestation():
    event=json.load(sys.stdin)
    # This log transport is for trusted scripted clients, not an authentication scheme.
    request=event['tool_input']
    good=event['tool_name']=='mcp__lab__save' and set(request)=={'op'} and event.get('session_id')
    if good:
        with (root/'event').open('x') as out:
            out.write(encode(dict(actor=event['session_id'],op=request['op'])))
    else:
        sys.exit(1)
    print('{}')

def save(args):
    signed=json.loads((root/'event').read_text())
    (root/'event').unlink()
    if args!={'op':signed['op']}:raise Conflict('not-bound')
    drafts=json.loads((root/'drafts').read_text())
    draft=drafts[signed['op']]
    snap=Snapshot(**dict(draft['snapshot'],scope=tuple(draft['snapshot']['scope'])))
    db=Lab(root)
    db.reserve(snap,signed['actor'],signed['op'],draft['body'])
    return db.finish(snap,signed['actor'],signed['op'],draft['body'])

def serve():
    for line in sys.stdin:
        r=json.loads(line)
        if 'id' not in r:continue
        method=r['method']
        params=r.get('params',{})
        result={}
        if method=='initialize':
            result=dict(protocolVersion=params['protocolVersion'],capabilities={'tools':{}},
                        serverInfo=dict(name='lab',version='1'))
        elif method=='tools/list':
            result=dict(tools=[dict(name='save',description='Attempt an isolated checkpoint save',
                     inputSchema=dict(type='object',properties=dict(op=dict(type='string')),required=['op']))])
        elif method=='tools/call':
            try:decision=save(params['arguments'])
            except Conflict as exc:decision=str(exc)
            except Exception:decision='unverified'
            with (root/'calls').open('a') as out:
                print(json.dumps(decision),file=out)
            result=dict(content=[dict(type='text',text=decision)],isError=decision!='committed')
        elif method=='resources/list':result={'resources':[]}
        elif method=='resources/templates/list':result={'resourceTemplates':[]}
        print(json.dumps(dict(jsonrpc='2.0',id=r['id'],result=result)),flush=True)

if __name__=='__main__':
    if sys.argv[1:] == ['pre']:attestation()
    else:serve()

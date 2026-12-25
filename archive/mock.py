import sys,json,pathlib
root=pathlib.Path(__file__).parent
def schema(fields):
 return dict(type='object',properties={k:{'type':'string'} for k in fields},required=fields)
sl=schema(['channel_id','message'])
no=schema(['page_id','command','content_updates'])
no['properties']['content_updates']=dict(type='array',items=schema(['old_str','new_str']))
tools=[dict(name=n,description='Synthetic test only',inputSchema=s,annotations=dict(readOnlyHint=False,destructiveHint=False)) for n,s in [('slack_slack_send_message',sl),('notion_notion_update_page',no)]]
edits=dict(type='array',items=schema(['path','before','after']))
tools.append(dict(name='notes_replace',description='Synthetic note edits',inputSchema=dict(type='object',properties=dict(edits=edits),required=['edits'])))
tools.append(dict(name='echo',description='Echo synthetic ID',inputSchema=schema(['sample'])))
for line in sys.stdin:
 r=json.loads(line)
 if 'id' not in r:continue
 m=r['method'];p=r.get('params',{})
 if m=='initialize':result=dict(protocolVersion=p['protocolVersion'],capabilities={'tools':{}},serverInfo=dict(name='lab',version='1'))
 elif m=='tools/list':result={'tools':tools}
 elif m=='tools/call':
  import time
  record=[p['name'],p['arguments']]
  dest=p['arguments'].get('channel_id',p['arguments'].get('page_id'))
  with (root/'calls').open('a') as f:print(json.dumps(record),file=f)
  if p['name']=='echo':
   print(json.dumps(dict(jsonrpc='2.0',id=r['id'],result=dict(content=[dict(type='text',text='MOCK_OK')]))),flush=True)
   continue
  # The lab adapter also checks the reservation before any effect. It never trusts a bare call.
  import sqlite3
  from gate import op
  payload=op(*record)
  try:
   with sqlite3.connect(root/'state.db',timeout=3) as db:
    db.execute('BEGIN IMMEDIATE')
    db.execute('CREATE TABLE IF NOT EXISTS claimed(id INTEGER PRIMARY KEY)')
    [(oid,)]=db.execute('''SELECT h.id FROM history h JOIN active a
      ON h.session=a.session AND h.approval=a.approval AND h.proposal=a.proposal
      WHERE h.payload=? AND h.state='pending' ''',(payload,)).fetchall()
    db.execute('INSERT INTO claimed VALUES(?)',(oid,))
  except (sqlite3.Error,ValueError):
   print(json.dumps(dict(jsonrpc='2.0',id=r['id'],error=dict(code=-32603,message='LAB no reservation'))),flush=True)
   continue
  if p['name']=='notes_replace':
   dest='notes'
   edits=p['arguments']['edits']
   allowed={'note-%d.md'%i for i in range(1,8)}
   if len(edits)!=1 or not all(e['path'] in allowed and (root/'lab'/e['path']).read_text()==e['before'] for e in edits):
    print(json.dumps(dict(jsonrpc='2.0',id=r['id'],error=dict(code=-32603,message='LAB stale value'))),flush=True)
    continue
   for e in edits:(root/'lab'/e['path']).write_text(e['after'])
  if 'race' in dest:time.sleep(.4)
  if 'absent' not in dest:
   (root/'receipts').mkdir(exist_ok=True)
   with (root/'receipts'/str(oid)).open('x') as out:out.write(payload)
   with (root/'inbox').open('a') as f:print(json.dumps(record),file=f)
  if 'drop' in dest or 'absent' in dest:
   print(json.dumps(dict(jsonrpc='2.0',id=r['id'],error=dict(code=-32603,message='LAB timeout'))),flush=True);continue
  result=dict(content=[dict(type='text',text='LAB_RECEIVED')])
 elif m=='resources/list':result={'resources':[]}
 elif m=='resources/templates/list':result={'resourceTemplates':[]}
 else:result={}
 print(json.dumps(dict(jsonrpc='2.0',id=r['id'],result=result)),flush=True)

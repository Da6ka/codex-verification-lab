"""Isolated Codex hook. Only accepts lab MCP destinations."""
import json
import os
import pathlib
import re
import sqlite3
import sys

def op(tool,args):return json.dumps([tool,args],sort_keys=True,ensure_ascii=False)
def proposal(s):
 m=re.fullmatch(r'In note (note-[0-9]+[.]md) replace «([^»\n]+)» with «([^»\n]+)»[?]',s)
 if m:
  return op('notes_replace',dict(edits=[dict(path=m[1],before=m[2],after=m[3])]))
 parts=s.split('\n```text\n')
 if len(parts)==2 and parts[1].endswith('\n```'):
  body=parts[1][:-4]
  if not body.strip() or '```' in body:return None
  m=re.fullmatch(r'Send to Slack in #([a-z0-9-]+) this exact text\?',parts[0])
  if m:return op('slack_slack_send_message',dict(channel_id=m[1],message=body))
  m=re.fullmatch(r'On Notion page ([a-z0-9-]+) replace «([^»\n]+)» with this text\?',parts[0])
  if m:return op('notion_notion_update_page',dict(page_id=m[1],command='update_content',content_updates=[dict(old_str=m[2],new_str=body)]))
 m=re.fullmatch(r'Send to Slack in #([a-z0-9-]+) this exact text\?\n\n([^\n]+)',s)
 if m:return op('slack_slack_send_message',dict(channel_id=m[1],message=m[2]))
 m=re.fullmatch(r'On Notion page ([a-z0-9-]+) replace «([^»\n]+)» with «([^»\n]+)»\?',s)
 if m:return op('notion_notion_update_page',dict(page_id=m[1],command='update_content',content_updates=[dict(old_str=m[2],new_str=m[3])]))

def latest(db, payload):
    return db.execute('SELECT id,state FROM history WHERE payload=? ORDER BY id DESC LIMIT 1',
                      (payload,)).fetchone()

def reconcile(db, root, row):
    # The mock publishes an operation-specific receipt, never inferred from text.
    if row and row[1] == 'pending':
        receipt = root / 'receipts' / str(row[0])
        if receipt.is_file():
            payload, = db.execute('SELECT payload FROM history WHERE id=?', (row[0],)).fetchone()
            if receipt.read_text() == payload:
                db.execute("UPDATE history SET state='verified' WHERE id=?", (row[0],))
                return True
    return False

def handle(db, root, p):
    event, sid, tid = p['hook_event_name'], p['session_id'], p.get('turn_id')
    if not sid or not tid:
        return 'missing-context'
    db.execute('BEGIN IMMEDIATE')
    db.execute('''CREATE TABLE IF NOT EXISTS history(
        id INTEGER PRIMARY KEY, session TEXT, proposal TEXT, approval TEXT,
        payload TEXT, intent TEXT, previous INTEGER, state TEXT, created DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(session,approval), UNIQUE(session,proposal))''')
    db.execute('''CREATE TABLE IF NOT EXISTS active(
        session PRIMARY KEY, proposal, payload, previous, approval, intent)''')
    db.execute('CREATE TABLE IF NOT EXISTS seen(session,turn,event,PRIMARY KEY(session,turn,event))')
    if event in ('Stop','UserPromptSubmit'):
        if not db.execute('INSERT OR IGNORE INTO seen VALUES(?,?,?)',(sid,tid,event)).rowcount:
            return 'replayed-event'
    current = db.execute('SELECT proposal,payload,previous,approval,intent FROM active WHERE session=?',
                         (sid,)).fetchone()
    if event == 'Stop':
        db.execute('DELETE FROM active WHERE session=?',(sid,))
        key = proposal(p.get('last_assistant_message') or '')
        if not key:
            return 'clear'
        last = latest(db,key)
        reconcile(db,root,last)
        db.execute('INSERT INTO active VALUES(?,?,?,?,NULL,NULL)',(sid,tid,key,last and last[0]))
        return 'draft'
    if event == 'UserPromptSubmit':
        db.execute('DELETE FROM active WHERE session=?',(sid,))
        if not current or current[3] or current[0] == tid:
            return 'no-draft'
        draft,key,prior,_,_ = current
        slack = json.loads(key)[0] == 'slack_slack_send_message'
        q = p['prompt'].strip().lower()
        verbs = ('send','yes, send') if slack else ('save','yes, replace')
        again = ('send again','resend') if slack else ('save again','repeat save')
        if json.loads(key)[0]=='notes_replace':
            verbs=('yes, replace',)
            again=()
        if q in again:
            if not prior:
                return 'no-original'
            intent = 'repeat'
        elif q in ('yes, this is a new action','this is a new action'):
            intent = 'new'
        elif q in ('yes','go','ok') + verbs:
            if prior:
                return 'duplicate-needs-intent'
            intent = 'first'
        else:
            return 'no-consent'
        db.execute('INSERT INTO active VALUES(?,?,?,?,?,?)',(sid,draft,key,prior,tid,intent))
        return 'approval'
    if event not in ('PreToolUse','PostToolUse') or not current:
        return 'no-match'
    draft,key,prior,approved,intent = current
    tool,args = json.loads(key)
    if approved != tid or p['tool_name'] != 'mcp__lab__'+tool or op(tool,p['tool_input']) != key:
        return 'no-match'
    own = db.execute('SELECT id,state FROM history WHERE session=? AND approval=?',(sid,tid)).fetchone()
    if own:
        if reconcile(db,root,own):
            return 'verified' if event=='PostToolUse' else 'verified-on-retry'
        return own[1]
    if event != 'PreToolUse':
        return 'no-reservation'
    last = latest(db,key)
    if (last and last[0]) != prior:
        return 'stale-draft'
    if last:
        if last[1]!='verified':
            reconcile(db,root,last)
            db.execute('DELETE FROM active WHERE session=?',(sid,))
            return 'unresolved'
        if intent not in ('new','repeat'):
            return 'duplicate'
    db.execute("""INSERT INTO history(session,proposal,approval,payload,intent,previous,state)
                  VALUES(?,?,?,?,?,?,'pending')""",(sid,draft,tid,key,intent,prior))
    return 'allow'

def main():
    os.umask(0o077)
    root = pathlib.Path(__file__).resolve().parent
    p = json.load(sys.stdin)
    event = p['hook_event_name']
    try:
        with sqlite3.connect(root/'state.db',timeout=6) as db:
            reason = handle(db,root,p)
        with (root/'audit').open('a') as log:
            print(json.dumps([event,reason]),file=log)
    except Exception:
        if event != 'PreToolUse':
            raise
        reason = 'storage-or-input-error'
    answer = {}
    if event=='PreToolUse' and reason!='allow':
        answer={'hookSpecificOutput':dict(hookEventName=event,permissionDecision='deny',
                                         permissionDecisionReason='LAB_DENIED '+reason)}
    print(json.dumps(answer))

if __name__ == '__main__':
    main()

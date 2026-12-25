import concurrent.futures
import json
import pathlib
import sqlite3
import tempfile
import threading
import unittest

import gate

class GuardTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)
        (self.root/'receipts').mkdir()
        self.db=self.root/'state.db'
        self.tool='mcp__lab__slack_slack_send_message'
        self.args={'channel_id':'lab','message':'test'}

    def event(self,ev,sid,tid,**kw):
        conn=sqlite3.connect(self.db,timeout=8)
        try:
            with conn:
                return gate.handle(conn,self.root,dict(hook_event_name=ev,session_id=sid,turn_id=tid,**kw))
        finally:
            conn.close()

    def approve(self,sid,tid,q='yes',target='lab'):
        self.event('Stop',sid,'d'+tid,last_assistant_message=f'Send to Slack in #{target} this exact text?\n\ntest')
        return self.event('UserPromptSubmit',sid,tid,prompt=q)

    def call(self,sid,tid,ev='PreToolUse',**data):
        return self.event(ev,sid,tid,tool_name=self.tool,tool_input=dict(self.args,**data))

    def test_race(self):
        self.approve('a','1')
        self.approve('b','2')
        sync=threading.Barrier(12)
        def run(i):
            sync.wait()
            return self.call('a','1') if i%2 else self.call('b','2')
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            outcomes=list(pool.map(run,range(12)))
        self.assertEqual(outcomes.count('allow'),1)
        self.assertEqual(outcomes.count('stale-draft'),6)

    def test_history(self):
        for n,(q,mode) in enumerate([('yes','first'),('this is a new action','new'),('send again','repeat')],1):
            t=str(n)
            self.assertEqual(self.approve('s',t,q),'approval')
            self.assertEqual(self.call('s',t),'allow')
            self.assertEqual(self.call('s',t),'pending')
            with sqlite3.connect(self.db) as db:
                row=db.execute('SELECT payload,intent,previous FROM history WHERE id=?',(n,)).fetchone()
            self.assertEqual(row[1:],(mode,n-1 or None))
            (self.root/'receipts'/t).write_text(row[0])
            self.assertEqual(self.call('s',t,'PostToolUse'),'verified')
            self.assertEqual(self.call('s',t),'verified')
            self.assertEqual(self.approve('s',t,q),'replayed-event')
            self.assertNotEqual(self.call('s',t),'allow')
        self.assertEqual(self.approve('t','4'),'duplicate-needs-intent')
        self.assertNotEqual(self.call('t','4'),'allow')

    def test_target(self):
        self.approve('a','1')
        self.assertEqual(self.call('a','1',channel_id='other'),'no-match')
        self.assertEqual(self.call('a','1',thread_ts='111'),'no-match')
        self.assertEqual(self.call('a','1'),'allow')
        self.approve('b','2',target='other')
        self.assertEqual(self.call('b','2',channel_id='other'),'allow')

    def test_uncertain(self):
        self.approve('s','1')
        self.assertEqual(self.call('s','1'),'allow')
        (self.root/'receipts'/'1').write_text('wrong')
        self.approve('s','2','this is a new action')
        self.assertEqual(self.call('s','2'),'unresolved')
        self.assertNotEqual(self.call('s','2'),'allow')

    def test_missing_session(self):
        self.approve('a','1')
        self.assertEqual(self.call('','1'),'missing-context')
        self.assertEqual(self.call('a','2'),'no-match')

    def test_damaged_reservation(self):
        self.approve('a','1')
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE active SET payload='malformed'")
        import shutil, subprocess, sys
        shutil.copyfile(gate.__file__,self.root/'gate.py')
        p=dict(hook_event_name='PreToolUse',session_id='a',turn_id='1',tool_name=self.tool,tool_input=self.args)
        r=subprocess.run([sys.executable,'-I','-B',self.root/'gate.py'],input=json.dumps(p),text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(r.stdout)['hookSpecificOutput']['permissionDecision'],'deny')

    def test_interrupted_turn(self):
        self.approve('a','1')
        self.assertEqual(self.call('a','1'),'allow')
        # A fresh hook process after context loss sees the pending operation.
        self.assertEqual(self.call('a','1'),'pending')
        self.approve('a','2','this is a new action')
        self.assertEqual(self.call('a','2'),'unresolved')

if __name__=='__main__':
    unittest.main()

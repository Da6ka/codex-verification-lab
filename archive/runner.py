import os,json,subprocess,sys,threading,queue,time,shutil
from pathlib import Path
import re
root=Path.cwd()
if not re.fullmatch(r'[/a-zA-Z0-9._-]+',str(root)) or not root.name.startswith('probe-'):
 raise RuntimeError('Use lab.py in a plain scratch path')
home=root/'home'
lab=root/'lab'
ch=home/'.codex'
binary=Path(os.environ['LAB_BINARY'])
env=dict(HOME=str(home),CODEX_HOME=str(ch),PATH='/usr/bin:/bin:/usr/sbin:/sbin',TMPDIR=str(root),LANG='en_US.UTF-8',USER='lab',NO_PROXY='127.0.0.1',PYTHONDONTWRITEBYTECODE='1')
def config(port,trust=''):
 (ch/'config.toml').write_text(f'''model = "gpt-6.3-astra"
model_provider = "isolated"
approval_policy = "never"
sandbox_mode = "read-only"
check_for_update_on_startup = false
[analytics]
enabled = false
[model_providers.isolated]
name = "Isolated"
base_url = "http://127.0.0.1:{port}/v1"
wire_api = "responses"
supports_websockets = false
request_max_retries = 0
stream_max_retries = 0
'''+trust)
def hook(name):
 return dict(type='command',command='/usr/bin/python3 -B '+str(root/'gate.py'),timeout=10,statusMessage='Checks consent and replay')
def sethooks(extra):
 (ch/'hooks.json').write_text('{"hooks":{}}')
class Lab:
 def __init__(self):
  policy='(version 1)(allow default)(deny network-outbound)(allow network-outbound (remote ip "localhost:*") (remote unix-socket))(deny file-write* (subpath "/Users"))(deny file-read-data (subpath "/Users"))(allow file-read-data (subpath "'+str(root)+'"))(allow file-write* (subpath "'+str(root)+'"))'
  self.p=subprocess.Popen(['/usr/bin/sandbox-exec','-p',policy,str(binary),'app-server'],env=env,cwd=lab,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  self.q=queue.Queue()
  def pump():
   for l in self.p.stdout:
    try:self.q.put(json.loads(l))
    except:pass
   self.q.put({})
  threading.Thread(target=pump,daemon=True).start()
  self.send('initialize',dict(clientInfo=dict(name='style_lab',title='Lab',version='0.1'),capabilities=dict(experimentalApi=True)),1)
  self.wait(1)
  self.send('initialized',{})
 def send(self,m,p,i=None):
  a=dict(method=m,params=p)
  if i:a.update(id=i)
  self.p.stdin.write(json.dumps(a)+'\n');self.p.stdin.flush()
 def get(self):
  r=self.q.get(timeout=30)
  if not r:
   diagnostic=self.p.stderr.read()
   for word in ('syntax','sandbox-exec','operation not permitted','invalid','denied','os error','No such file','panic'):
    if word.lower() in diagnostic.lower(): print('diag',word)
   raise RuntimeError('exit')
  if 'error' in r and 'id' in r:
   print('rpc',r['id'],r['error']['code'],'failure');raise RuntimeError('rpc')
  return r
 def wait(self,i):
  while True:
   r=self.get()
   if r.get('id')==i:return r['result']
 def close(self):
  self.p.stdin.close()
  try:self.p.wait(timeout=2)
  except:self.p.terminate()
 def hooks(self):
  self.send('hooks/list',dict(cwds=[str(lab)]),2);return self.wait(2)

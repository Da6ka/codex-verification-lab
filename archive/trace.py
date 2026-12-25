"""Log only the event and tool names in the synthetic workspace."""
import json,sys
from pathlib import Path
p=json.load(sys.stdin)
root=Path(__file__).parent
with (root/'events').open('a') as f:
    print(json.dumps([p['hook_event_name'],p.get('tool_name','-')]),file=f)
if (root/'fault').exists() and p['hook_event_name']=='PreToolUse':
    kind=(root/'fault').read_text()
    if kind in ('empty','unguarded-write'):sys.exit(0)
    if kind=='exit':sys.exit(1)
    if kind=='invalid':print('{');sys.exit(0)
    if kind=='timeout':
        import time
        time.sleep(3)
print('{}')

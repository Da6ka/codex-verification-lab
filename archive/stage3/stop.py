"""One correction at most per protected turn. No writes to the proposed report."""
import json
from pathlib import Path
import sys
from evidence import digest, load, render

fallback='Unconfirmed. The evidence is unavailable or changed. No verified result.'
def check(root,event):
    binding=load(root/'binding.json')
    if event.get('session_id')!=binding['session']:
        return 'outside',{}
    turn=event.get('turn_id')
    if not turn or event.get('hook_event_name')!='Stop':
        return 'missing-context',{'systemMessage':'LAB_UNRESOLVED. Missing turn context.'}
    try:
        expected=render(root/'fixture',binding['pin'],'chat')
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError):
        expected=fallback
    if event.get('last_assistant_message')==expected:
        return ('abstained' if expected==fallback else 'verified'),{}
    marker=root/('retry-'+digest(json.dumps([binding['session'],turn]).encode()))
    try:
        if event.get('stop_hook_active'):
            raise FileExistsError
        marker.touch(exist_ok=False)
    except FileExistsError:
        return 'unresolved',{'systemMessage':'LAB_UNRESOLVED. Correction limit reached. Do not save.'}
    return 'repair',{'decision':'block','reason':'LAB_DENIED. Use only these verified statements. No tools.\n'+expected}

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    try:
        state,decision=check(root,json.load(sys.stdin))
    except Exception:
        state,decision='unresolved',{'systemMessage':'LAB_UNRESOLVED. No verification result.'}
    with (root/'audit').open('a') as log:
        print(json.dumps(state),file=log)
    print(json.dumps(decision))

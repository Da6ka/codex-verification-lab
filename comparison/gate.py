"""One private draft. Only the exact reviewed bytes may cross this output boundary."""
import hashlib
def identity(source,text):
    return hashlib.sha256((source+'\0'+text).encode()).hexdigest()

def deliver(source, draft, review, rewrite, emit, audit):
    if not source.strip() or not draft.strip(): return 'invalid'
    text=draft
    for attempt in range(2):
        bound=identity(source,text)
        audit.append('review-start')
        try:
            verdict=review(source,text)
            if type(verdict)!=tuple or len(verdict)!=2 or verdict[0]!=bound:
                return 'unbound'
            reply=verdict[1]
            if type(reply)!=str: return 'malformed'
            if reply=='PASS':
                audit.append('approved')
                emit(text)
                return 'released'
            if not reply.startswith('HOLD ') or not reply[5:].strip(): return 'malformed'
            audit.append('held')
            if attempt: return 'withheld'
            text=rewrite(source,text,reply)
            if type(text)!=str or not text.strip(): return 'invalid'
        except (RuntimeError, ValueError, TimeoutError, OSError):
            return 'fault'
    return 'withheld'

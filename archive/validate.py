"""Reconcile a synthetic outreach report against an independently supplied scope and index."""
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from itertools import product
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def stamp(s):
    return datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')


def identifier(s):
    require(isinstance(s, str) and re.fullmatch('[a-zA-Z0-9_-]{1,48}', s), 'invalid-id')
    return s


def index(records, key):
    result = {}
    require(type(records) is list, 'invalid-list')
    for row in records:
        name = identifier(row[key])
        require(name not in result, 'duplicate-' + key + '/' + name)
        result[name] = row
    return result


def compare(scope, source, report):
    start, end = stamp(scope['start']), stamp(scope['end'])
    require(start < end, 'invalid-period')
    require(report['scope'] == scope == source['scope'], 'scope-mismatch')
    pairs = set()
    for field in ('vacancies', 'channels'):
        values = scope[field]
        require(type(values) is list and values and len(set(map(identifier, values))) == len(values),
                'invalid-' + field)
    require(set(scope['sources']) == set(scope['channels']), 'source-plan')
    for origin in scope['sources'].values():
        identifier(origin)
    require(scope['method']=='first-cold-per-person-v1', 'invalid-method')
    expected = set(product(scope['vacancies'], scope['channels']))
    errors, gaps = [], []
    def error(kind, rid):
        errors.append(kind + '/' + rid)
    def gap(kind, rid):
        gaps.append(kind + '/' + rid)

    inventory = {}
    missing_source = False
    for part in source['exports']:
        pair = identifier(part['vacancy']), identifier(part['channel'])
        key = '/'.join(pair)
        require(pair in expected and pair not in pairs, 'unexpected-export/' + key)
        require(part['source'] == scope['sources'][pair[1]], 'wrong-source/' + key)
        pairs.add(pair)
        status = part['status']
        require(status in ('complete', 'limited', 'unavailable'), 'invalid-export/' + key)
        require(type(part['ids']) is list, 'invalid-roster')
        if status != 'complete':
            identifier(part['reason'])
            gap(status, key)
            missing_source = True
        if status == 'unavailable':
            require(not part['ids'], 'unavailable-with-rows/' + key)
        for rid in part['ids']:
            require(identifier(rid) not in inventory, 'duplicate-roster/' + rid)
            inventory[rid] = pair
    for pair in sorted(expected - pairs):
        error('missing-export', '/'.join(pair))
    rows = index(source['records'], 'id')
    decisions = index(report['decisions'], 'id')
    for table, records in [('record', rows), ('decision', decisions)]:
        for rid in sorted(inventory.keys() - records.keys()):
            error('missing-' + table, rid)
        for rid in sorted(records.keys() - inventory.keys()):
            error('extra-' + table, rid)

    by_role = defaultdict(list)
    evidence = set()
    uncertain = set()
    reasons = Counter()
    for rid, pair in inventory.items():
        if rid not in rows or rid not in decisions:
            continue
        row, dec = rows[rid], decisions[rid]
        who = identifier(row['person'])
        require((row['vacancy'], row['channel']) == pair, 'misplaced-record/' + rid)
        action = dec['action']
        require(action in ('include','exclude','review'), 'invalid-action/' + rid)
        reasons[action] += 1
        if dec.get('evidence') != rid or not dec.get('reason'):
            error('missing-basis', rid)
        hist = row['history']
        require(hist in ('complete','partial','unavailable'), 'invalid-history/' + rid)
        limit = row['limit']
        require(limit is None or type(limit) is int and limit > 0, 'invalid-limit/' + rid)
        for field in ('exhausted','possible_duplicate'):
            require(type(row[field]) is bool, 'invalid-flag/' + rid)
        # Pagination is controlled by the independently supplied source index.
        if limit is not None:
            require(type(row['pages']) is list and row['pages'], 'invalid-pages/' + rid)
            require(all(type(n) is int and 0 <= n <= limit for n in row['pages']), 'invalid-pages/' + rid)
            require(sum(row['pages'])==len(row['events']), 'history-count/' + rid)
            if row['exhausted'] and row['pages'][-1]==limit and not row.get('end_receipt'):
                gap('unproven-end', rid)
                uncertain.add(who)
        if hist != 'complete' or not row['exhausted']:
            gap('limited-history' if limit else 'incomplete-history', rid)
            uncertain.add(who)
        if row['possible_duplicate']:
            gap('possible-duplicate', rid)
            uncertain.add(who)
        if row['kind'] == 'unrelated':
            # Only an independent per-record classification can support exclusion.
            if action != 'exclude' or row.get('basis') not in ('not-recruiting','outside-role') or dec.get('reason') != row.get('basis'):
                error('unjustified-exclusion', rid)
            continue
        require(row['kind'] in ('conversation','unknown'), 'invalid-kind/' + rid)
        if row['kind'] == 'unknown' or action == 'review':
            gap('unresolved', rid)
            uncertain.add(who)
            if action != 'review':
                error('unresolved-decision', rid)
            continue
        if action != 'include' or dec.get('reason') != 'in-scope':
            error('unjustified-exclusion', rid)
        require(type(row['events']) is list, 'invalid-events')
        if not row['events']:
            gap('empty-history', rid)
            uncertain.add(who)
        for event in row['events']:
            eid = identifier(event['event'])
            require(eid not in evidence, 'duplicate-event/' + eid)
            evidence.add(eid)
            direction = event['direction']
            require(direction in ('out','in'), 'invalid-direction/' + eid)
            when = stamp(event['at'])
            require(start <= when < end, 'outside-window/' + eid)
            if event['origin'] != 'original':
                gap('indirect-evidence', eid)
                uncertain.add(who)
            by_role[who, pair[0]].append((when, pair[1], direction, eid))

    # One episode per person and vacancy. A separate inbound role cannot hide a cold contact.
    cold = defaultdict(list)
    for (who, role), events in by_role.items():
        ordered = sorted(events)
        first = ordered[0]
        if len({(e[1],e[2]) for e in ordered if e[0] == first[0]}) > 1:
            gap('ambiguous-first', who)
            uncertain.add(who)
        if who in uncertain or first[2] == 'in':
            continue
        cold[who].append((first,any(e[2]=='in' and e[0]>first[0] for e in ordered)))
    expected_contacts = {}
    for who, episodes in cold.items():
        first = min(e[0] for e in episodes)
        if len({e[0][1] for e in episodes if e[0][0]==first[0]}) > 1:
            gap('ambiguous-first', who)
            uncertain.add(who)
        if who not in uncertain:
            expected_contacts[who] = dict(person=who,channel=first[1],first_event=first[3],
                                          replied=any(reply for _,reply in episodes))
    contacts = index(report['contacts'], 'person')
    for who in sorted(expected_contacts.keys() - contacts.keys()):
        error('missing-reply' if expected_contacts[who]['replied'] else 'missing-nonreply', who)
    for who in sorted(contacts.keys() - expected_contacts.keys()):
        error('unsupported-contact', who)
    for who in sorted(contacts.keys() & expected_contacts.keys()):
        got, want = contacts[who], expected_contacts[who]
        if got.get('first_event') != want['first_event'] or got.get('channel') != want['channel']:
            error('unsupported-channel', who)
        if got.get('replied') is not want['replied']:
            error('wrong-reply', who)

    def totals(items):
        items = list(items)
        return {'contacted':len(items),'replied':sum(r['replied'] for r in items)}
    counts = totals(expected_contacts.values())
    counts['channels'] = {ch:totals(r for r in expected_contacts.values() if r['channel']==ch)
                          for ch in scope['channels']}
    if json.dumps(counts,sort_keys=True) != json.dumps(report['totals'],sort_keys=True):
        errors.append('totals-mismatch')
    if missing_source:
        gaps.append('first-channel-and-replies-provisional')
    return dict(status='error' if errors else 'partial' if gaps else 'verified-in-scope',
                errors=errors,limitations=gaps,records=len(inventory),decisions=dict(reasons),
                unresolved_people=len(uncertain),verified_totals=None if errors or gaps else counts)


def validate(scope, source, report):
    try:
        return compare(scope, source, report)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        # Never echo arbitrary input or private fields in errors.
        reason = str(exc) if isinstance(exc, ValueError) and re.fullmatch('[a-zA-Z0-9_/-]+', str(exc)) else 'invalid-input'
        return dict(status='error', errors=[reason], limitations=[], verified_totals=None)


def unique_object(items):
    require(len(dict(items)) == len(items), 'duplicate-json-key')
    return dict(items)


if __name__ == '__main__':
    try:
        require(len(sys.argv)==4, 'expected-scope-source-report')
        result = validate(*(json.loads(Path(p).read_text(),object_pairs_hook=unique_object) for p in sys.argv[1:]))
    except (ValueError, OSError, RecursionError):
        result = dict(status='error', errors=['invalid-input'],limitations=[],verified_totals=None)
    print(json.dumps(result, indent=2))
    sys.exit({'verified-in-scope':0, 'partial':2, 'error':1}[result['status']])

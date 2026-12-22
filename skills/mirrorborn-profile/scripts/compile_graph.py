"""Compile merged partitions into one knowledge-graph snapshot.

  compile_graph.py --resolved resolved.json --claims DIR --decisions decisions.json [more.json ...] [--queue queue.json] [--rules DIR]
      [--answers queue-calibration.json ...] --out knowledge.json
Deterministic: applies post-merge identity aliases, owner statements, then joins person cards, claims, dyads, the
pushed review queue and network rules into one file. Judgment stays in the inputs.
decisions.json may hold `post_merge` {old_id: new_id}, `adjustments` [{person, field, value, by: owner|main_agent,
source}], `claim_merges` [{keep, merge: [ids], value, by, note}] (duplicates: evidence and from_items are unioned),
`claim_overrides` [{claim, status, predicate, value, object, time, superseded_by, pinned, by, note}], `claim_rollups`
[{id, subject, predicate, value, dimension, time, object, members: [ids], by, note}] and `answers_applied` [queue ids].
A superseded claim keeps its place with time.end and superseded_by; nothing is deleted for being outdated.
A roll-up adds one pattern claim (evidence unioned from its members, `rolled_from`); each member keeps its place
and gains `rolled_into`. A merge across two people (one event stored under both) keeps one fact and points the
other person at it through `mentions`. `pinned` claims are always in the runtime's resident layer. `questions`
(from propose_consolidation.py) join the review queue for the owner's form; `adjustments` may set a person's `name`.
--answers attaches the owner's exported review to the queue: an unedited confirmation fixes the queue's claims
(owner_fixed); an edited answer is reported as pending until the main agent turns it into decisions and lists the
queue id in `answers_applied`.
"""
import argparse, glob, json, re
from rule_schema import remap_rule_people, rule_people
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--resolved', required=True)
ap.add_argument('--claims', required=True)
ap.add_argument('--decisions', required=True, nargs='+')
ap.add_argument('--queue')
ap.add_argument('--rules')
ap.add_argument('--answers', nargs='*', default=[])
ap.add_argument('--out', required=True)
a = ap.parse_args()
res = json.loads(Path(a.resolved).read_text())
def merged_decisions(paths):
    """Several decision files (the main file plus reviewed proposal files) read as one: lists are joined,
    mappings merged (later files win), anything else replaced. `problems` are reports, not decisions."""
    out = {}
    for path in paths:
        for key, value in json.loads(Path(path).read_text()).items():
            if key == 'problems':
                continue
            if isinstance(value, list):
                out[key] = out.get(key, []) + value
            elif isinstance(value, dict):
                out[key] = {**out.get(key, {}), **value}
            else:
                out[key] = value
    return out


dec = merged_decisions(a.decisions)
# A question may carry the effect of its preselected answer (`on_confirm`, e.g. an identity merge). When the
# owner confirms it unedited, apply the effect before ids are resolved; edited answers stay with the main agent.
confirmed = set()
for f in a.answers:
    for x in json.loads(Path(f).read_text()).get('answers', []):
        if x.get('reviewed') and not (x.get('edited') or x.get('off') or x.get('text')
                                      or x.get('choice', x.get('preselected')) != x.get('preselected')):
            confirmed.add(x['id'])
for q in (json.loads(Path(a.queue).read_text()) if a.queue else []) + dec.get('questions', []):
    if q.get('id') in confirmed and q.get('on_confirm'):
        for key, value in q['on_confirm'].items():
            dec[key] = ({**dec.get(key, {}), **value} if isinstance(value, dict) else dec.get(key, []) + list(value))
        dec.setdefault('answers_applied', []).append(q['id'])
alias = dec.get('post_merge', {})
fix = lambda x: alias.get(x, x) if isinstance(x, str) else x
def scoped_alias(item):
    # Keep scan/source scope and evidence; post-merge IDs also apply to alias
    # users and relative persons. Role sentinels are never resolved as IDs.
    return {**item, 'private': bool(item.get('private')),
        **{field: fix(item.get(field, '')) if isinstance(item.get(field), str)
        and re.fullmatch(r'[pn]_[0-9a-f]{12}', item[field]) else item.get(field, '')
        for field in ('used_by', 'relative_to')}}
owner = res['owner']
base = {p['id']: p for p in res['people']}
def base_person(pid):
    return base.get(pid) or base.get(next((k for k, v in alias.items() if v == pid), ''), {})
idpat = re.compile(r'\b[pn]_[0-9a-f]{12}\b')

parts = {Path(f).stem: json.loads(Path(f).read_text()) for f in sorted(glob.glob(f'{a.claims}/*.json'))}
claims, dyads, cards, dropped, flags = [], {}, {}, [], []
for pid, d in parts.items():
    for c in d.get('claims', []):
        c = {**c, 'partition': pid, 'subject': fix(c['subject'])}
        if c.get('object'):
            c['object'] = fix(c['object'])
        # Explicit mentions from consolidation, plus any ids written in value/note.
        c['mentions'] = sorted(({fix(x) for x in c.get('mentions', []) if isinstance(x, str)}
                                | {fix(x) for x in idpat.findall(c.get('note', '') + ' ' + c.get('value', ''))})
                               - {c['subject'], c.get('object')})
        claims.append(c)
    for y in d.get('dyads', []):
        y = {**y, 'person': fix(y['person']), 'partition': pid}
        if y['person'] in dyads:
            prev = dyads[y['person']]
            prev['active_periods'] = prev.get('active_periods', []) + y.get('active_periods', [])
            prev['evidence'] = prev.get('evidence', []) + y.get('evidence', [])
            prev['from_items'] = prev.get('from_items', []) + y.get('from_items', [])
        else:
            dyads[y['person']] = y
    for card in d.get('people', []):
        cid = fix(card['id'])
        card = {**card, 'aliases': [scoped_alias(x) for x in card.get('aliases', [])]}
        if cid in cards:
            old = cards[cid]
            # Equal text used by different people is a different scoped alias.
            old['aliases'] += [x for x in card.get('aliases', []) if x not in old['aliases']]
            old['facts_claim_ids'] = old.get('facts_claim_ids', []) + card.get('facts_claim_ids', [])
        else:
            cards[cid] = {**card, 'id': cid, 'partition': pid}
    dropped += [{**x, 'partition': pid} for x in d.get('dropped', [])]
    flags += [{**x, 'partition': pid} for x in d.get('identity_flags', [])]

renamed = {}
for s in dec.get('adjustments', []):
    pid = fix(s['person'])
    if s['field'] == 'closeness':
        if pid in cards:
            cards[pid]['closeness'] = s['value']
        if pid in dyads:
            dyads[pid]['closeness'] = s['value']
    elif s['field'] == 'relation_to_owner' and pid in cards:
        cards[pid]['relation_to_owner'] = s['value']
    elif s['field'] == 'display_name' and pid in cards:
        cards[pid]['display_name'] = s['value']
    elif s['field'] == 'name':
        renamed[pid] = s['value']
    (cards.get(pid) or {}).setdefault('adjustments', []).append(s)

rules = []
if a.rules:
    for f in sorted(glob.glob(f'{a.rules}/*.json')):
        r = json.loads(Path(f).read_text())
        # Preserve hierarchical and archived flat rules; never invent subclaims from flat prose.
        rules += [{**remap_rule_people(x, fix), 'partition': Path(f).stem,
                   'observed_with': [fix(p) for p in x.get('observed_with', [])],
                   'dyad': fix(x.get('dyad'))} for x in r.get('rules', [])]
used = {p for x in rules for p in rule_people(x) if p in base or p in cards} | {owner} | {c['subject'] for c in claims} | {c['object'] for c in claims if c.get('object')} | set(dyads) | set(cards) \
       | {x for c in claims for x in c['mentions']}
# An alias can reference a person who has no fact or card of their own. Retain
# those nodes, including transitive alias dependencies, rather than dangling IDs.
while True:
    known_people = {fix(pid) for pid in base} | set(cards)
    dependencies = {item.get(field) for pid in used
        for original in (cards.get(pid, {}).get('aliases') or base_person(pid).get('aliases', []))
        for item in [scoped_alias(original)]
        for field in ('used_by', 'relative_to')
        if item.get(field) in known_people}
    if dependencies <= used:
        break
    used |= dependencies
people = []
for pid in sorted(used):
    b = base_person(pid)
    card = cards.get(pid, {})
    people.append({'id': pid, 'name': renamed.get(pid) or b.get('name', pid), 'display_name': renamed.get(pid) or card.get('display_name') or ('本人' if pid == owner else b.get('name', pid)),
                   'is_owner': pid == owner, 'status': b.get('status', ''), 'accounts': b.get('accounts', []),
                   'merged_from': b.get('roster_ids', []) + [k for k, v in alias.items() if v == pid],
                   'aliases': card.get('aliases') or [scoped_alias(x) for x in b.get('aliases', [])],
                   'relation_to_owner': card.get('relation_to_owner', []), 'closeness': card.get('closeness', ''),
                   'summary': card.get('summary', ''), 'has_card': bool(card), 'adjustments': card.get('adjustments', []),
                   'merge_note': b.get('merge_note', '')})
by_claim = {c['id']: c for c in claims}
if len(by_claim) != len(claims):
    seen, dup = set(), set()
    for c in claims:
        (dup if c['id'] in seen else seen).add(c['id'])
    raise SystemExit(f'duplicate claim ids across claim files: {sorted(dup)[:10]}')
merged_into = {}
for m in dec.get('claim_merges', []):
    keep = by_claim.get(m['keep'])
    if not keep:
        continue
    for cid in m.get('merge', []):
        other = by_claim.get(cid)
        if not other or other is keep or other.get('status') == 'owner_fixed':
            continue
        keep['evidence'] = keep.get('evidence', []) + [e for e in other.get('evidence', []) if e not in keep.get('evidence', [])]
        keep['from_items'] = sorted(set(keep.get('from_items', [])) | set(other.get('from_items', [])))
        if other['subject'] != keep['subject'] and other['subject'] not in (keep.get('object'), *keep.get('mentions', [])):
            keep['mentions'] = sorted({*keep.get('mentions', []), other['subject']})      # one stored fact, both people point at it
        keep.setdefault('merged_from', []).append(cid)
        merged_into[cid] = keep['id']
    if m.get('value') and keep.get('status') != 'owner_fixed':
        keep['value'] = m['value']
claims = [c for c in claims if c['id'] not in merged_into]
by_claim = {c['id']: c for c in claims}
for o in dec.get('claim_overrides', []):
    c = by_claim.get(o['claim'])
    if c:
        for key in ('status', 'predicate', 'value', 'time', 'superseded_by', 'mentions', 'pinned', 'note'):
            if key in o:
                c[key] = o[key]
        if o.get('object'):
            c['object'] = fix(o['object'])
        c.setdefault('overrides', []).append(o)

# Roll-ups: repeated one-off events about one subject become a pattern claim; the events stay, linked to it.
rollup_problems = []
for r in dec.get('claim_rollups', []):
    subject = fix(r.get('subject', ''))
    members = [by_claim[m] for m in dict.fromkeys(merged_into.get(m, m) for m in r.get('members', [])) if m in by_claim]
    if (not r.get('id') or r['id'] in by_claim or len(members) < 2 or len(members) != len(r.get('members', []))
            or any(c['subject'] != subject or c.get('rolled_into') or c.get('kind') == 'relation' for c in members)):
        rollup_problems.append({'rollup': r.get('id'), 'issue': 'a roll-up needs a new id and two or more live, unrolled facts about its subject'})
        continue
    evidence = []
    for c in members:
        evidence += [e for e in c.get('evidence', []) if e not in evidence]
    pattern = {'id': r['id'], 'kind': 'fact', 'subject': subject, 'predicate': r['predicate'], 'object': fix(r['object']) if r.get('object') else '',
               'value': r['value'], 'direction': '', 'dimension': r['dimension'], 'basis': 'consolidation', 'topics': sorted({t for c in members for t in c.get('topics', [])}),
               'mentions': sorted({x for c in members for x in c.get('mentions', [])}), 'source': 'roll-up', 'modality': '事实',
               'time': r['time'], 'evidence': evidence, 'from_items': sorted({x for c in members for x in c.get('from_items', [])}),
               'status': 'default_accepted', 'question': '', 'note': r.get('note', ''), 'rolled_from': [c['id'] for c in members],
               'by': r.get('by', 'main_agent')}
    for c in members:
        c['rolled_into'] = pattern['id']
    claims.append(pattern)
    by_claim[pattern['id']] = pattern

# Supersession links must survive merges and point at a live claim about the same subject.
supersession_problems = []
for c in claims:
    if c.get('superseded_by') is None:
        continue
    c['superseded_by'] = merged_into.get(c['superseded_by'], c['superseded_by'])
    newer = by_claim.get(c['superseded_by'])
    if not newer or newer is c or newer['subject'] != c['subject']:
        supersession_problems.append({'claim': c['id'], 'issue': 'superseded_by must name another live claim about the same subject'})
    elif not (c.get('time') or {}).get('end'):
        supersession_problems.append({'claim': c['id'], 'issue': 'superseded claim needs time.end'})

queue = json.loads(Path(a.queue).read_text()) if a.queue else []
queue += [q for q in dec.get('questions', []) if q.get('id') not in {x.get('id') for x in queue}]
answers, person_notes = {}, {}
for f in a.answers:
    receipt = json.loads(Path(f).read_text())
    if receipt.get('owner') and receipt['owner'] != owner:
        raise ValueError(f'Calibration owner does not match: {f}')
    for note in receipt.get('person_notes', []):
        if note.get('text', '').strip():
            person_notes[note['person']] = note
    for x in receipt.get('answers', []):
        if x.get('reviewed') or x['id'] not in answers:
            answers[x['id']] = x
applied, pending = set(dec.get('answers_applied', [])), []
for q in queue:
    ans = answers.get(q['id'])
    if not ans:
        continue
    if ans.get('question', q['question']) != q['question'] or ans.get('preselected', q['preselected']) != q['preselected']:
        raise ValueError(f'Calibration receipt does not match queue item {q["id"]}')
    for field in ('claims', 'evidence'):
        if field in ans and ans[field] != q.get(field, []):
            raise ValueError(f'Calibration receipt {field} changed for queue item {q["id"]}')
    q['answer'] = {k: ans.get(k) for k in ('choice', 'off', 'text', 'edited', 'reviewed', 'at')}
    edited = bool(ans.get('edited') or ans.get('off') or ans.get('text')
                  or ans.get('choice', q['preselected']) != q['preselected'])
    q['answer']['edited'] = edited
    if ans.get('reviewed') and not edited:
        for cid in q.get('claims', []):
            if cid in by_claim:
                by_claim[cid]['status'] = 'owner_fixed'
    elif ans.get('reviewed') and q['id'] not in applied:
        pending.append(q['id'])
    q['answer']['state'] = 'confirmed' if ans.get('reviewed') and not edited else 'applied' if q['id'] in applied else 'pending' if ans.get('reviewed') else 'unreviewed'

# An explicit unresolved fact/relation review is itself recorded uncertainty.
# Propagate that status to the canonical claim without rewriting its content or
# downgrading an owner-confirmed fixed point. Source partition files stay intact.
for q in queue:
    if q.get('kind') not in ('fact', 'relation'):
        continue
    if (q.get('answer') or {}).get('state') in ('confirmed', 'applied'):
        continue
    for cid in q.get('claims', []):
        c = by_claim.get(cid)
        if not c or c.get('status') == 'owner_fixed':
            continue
        c.setdefault('review_original_status', c.get('status'))
        c['status'] = 'needs_owner'
        first_review = not c.get('pending_reviews')
        review = {'queue_id': q['id'], 'kind': q['kind'], 'question': q.get('question', ''),
                  'why': q.get('why', ''), 'preselected': q.get('preselected', '')}
        if review not in c.setdefault('pending_reviews', []):
            c['pending_reviews'].append(review)
        if first_review and q.get('question'):
            c.setdefault('review_original_question', c.get('question', ''))
            c['question'] = q.get('question', '')
# Partitions consolidate independently, so the same fact can appear twice. Report candidates
# (same subject, dimension and predicate stem) for the main agent; never merge silently.
stem = lambda p: re.split(r'[-—·（(：:]', p or '', maxsplit=1)[0].strip()
groups = {}
for c in claims:
    if c['kind'] == 'fact' and not (c.get('time') or {}).get('end'):
        groups.setdefault((c['subject'], c.get('dimension'), stem(c.get('predicate'))), []).append(c['id'])
duplicate_candidates = [{'subject': k[0], 'dimension': k[1], 'predicate_stem': k[2], 'claims': v}
                        for k, v in groups.items() if len(v) > 1]
out = {'owner': owner, 'people': people, 'claims': claims, 'dyads': list(dyads.values()), 'rules': rules, 'queue': queue,
       'owner_feedback': dec.get('owner_feedback', []),
       'identity_flags': flags, 'dropped': dropped, 'answers_pending': pending,
       'duplicate_candidates': duplicate_candidates, 'supersession_problems': supersession_problems, 'rollup_problems': rollup_problems,
       'person_notes': list(person_notes.values()),
       'person_notes_pending': [pid for pid, note in person_notes.items()
                                if pid not in dec.get('person_notes_applied', {})
                                or dec['person_notes_applied'][pid] != note.get('at')],
       'merge': {'post_merge': alias, 'adjustments': dec.get('adjustments', []), 'claim_overrides': dec.get('claim_overrides', [])}}
Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({'people': len(people), 'cards': len(cards), 'claims': len(claims), 'facts': sum(c['kind'] == 'fact' for c in claims),
                  'relations': sum(c['kind'] == 'relation' for c in claims), 'dyads': len(dyads), 'rules': len(rules), 'queue': len(queue),
                  'answered': sum('answer' in q for q in queue), 'answers_pending': pending,
                  'duplicate_candidates': len(duplicate_candidates),
                  'supersession_problems': len(supersession_problems), 'rollups': len(dec.get('claim_rollups', [])) - len(rollup_problems), 'rollup_problems': len(rollup_problems)}, ensure_ascii=False))

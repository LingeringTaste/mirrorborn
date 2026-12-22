"""Seed roster.json for a run from corpus metadata and, optionally, the previous run's knowledge snapshot.

  seed_roster.py --corpus DIR [--prior knowledge.json] [--min-group-messages 20] [--out DIR/roster.json]
People come from direct counterparts and active members of groups the owner speaks in, named by the owner's remark,
then nickname, with group nicknames as scoped aliases. With --prior, people from the last snapshot are carried
forward by account (people without accounts too) with their aliases, relations, closeness and summary: anything the
owner confirmed or corrected becomes status `confirmed` (a fixed point); the rest stays `seed`.
"""
import argparse, collections, hashlib, json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--corpus', required=True)
ap.add_argument('--prior')
ap.add_argument('--min-group-messages', type=int, default=20)
ap.add_argument('--out')
a = ap.parse_args()
corpus = Path(a.corpus)
d = json.loads((corpus / 'directory.json').read_text())
owner, accounts = d['owner'], d['accounts']
titles = {c['id']: c['title'] for c in d['conversations']}
pid = lambda acc: 'p_' + hashlib.sha256(f'person|{acc}'.encode()).hexdigest()[:12]

volume = collections.Counter()
for line in (corpus / 'messages.jsonl').open():
    m = json.loads(line)
    if m['author_id'] and m['author_id'] != owner:
        volume[(m['author_id'], m['conversation_id'])] += 1
owner_groups = {c['id'] for c in d['conversations'] if c['kind'] == 'group' and c['owner_messages']}
chosen = {c['id'] for c in d['conversations'] if c['kind'] == 'direct' and c['id'] != owner}
chosen |= {acc for (acc, conv), n in volume.items() if conv in owner_groups and n >= a.min_group_messages}


def person(acc, status='seed'):
    info = accounts.get(acc, {})
    aliases = []
    if info.get('remark'):
        aliases.append({'value': info['remark'], 'kind': 'owner_remark', 'used_by': 'owner'})
    if info.get('nick'):
        aliases.append({'value': info['nick'], 'kind': 'self_display_name', 'used_by': 'self'})
    for g, n in info.get('group_names', {}).items():
        aliases.append({'value': n, 'kind': 'group_nickname', 'used_by': 'self', 'relative_to': titles.get(g, g)})
    return {'person_id': pid(acc), 'name': info.get('remark') or info.get('nick') or acc, 'aliases': aliases, 'accounts': [acc],
            'relation_to_owner': [], 'closeness': '', 'summary': '', 'status': status}


people = {owner: {**person(owner, 'owner'), 'name': '本人'}}
for acc in sorted(chosen):
    people[acc] = person(acc)

carried = 0
if a.prior:
    k = json.loads(Path(a.prior).read_text())
    fixed_claims = collections.defaultdict(list)
    for c in k.get('claims', []):
        if c.get('status') == 'owner_fixed':
            fixed_claims[c['subject']].append(c)
            if c.get('object'):
                fixed_claims[c['object']].append(c)
    answered = {p for q in k.get('queue', []) if (q.get('answer') or {}).get('reviewed') for p in q.get('people', [])}
    for p in k['people']:
        owner_touched = any(s.get('by') == 'owner' for s in p.get('adjustments', [])) or p['id'] in answered or bool(fixed_claims.get(p['id']))
        rels = [f"{r.get('label') or r['type']}（{r['type']}，{r.get('time', 'unknown')}）" if isinstance(r, dict) else r for r in p.get('relation_to_owner', [])]
        entry = {'person_id': p['id'], 'name': p.get('display_name') or p.get('name'), 'accounts': p.get('accounts', []),
                 'aliases': [{'value': x['value'], 'kind': 'private' if x.get('private') else 'alias', 'used_by': x.get('used_by', ''),
                              'relative_to': x.get('relative_to', '')} for x in p.get('aliases', [])],
                 'relation_to_owner': rels, 'closeness': p.get('closeness', ''), 'summary': p.get('summary', ''),
                 'status': 'owner' if p.get('is_owner') else 'confirmed' if owner_touched else 'seed'}
        keys = [x for x in p.get('accounts', []) if x in people] or [p['id']]
        for key in keys[1:]:
            people.pop(key, None)
        base = people.get(keys[0])
        if base:
            seen = {x['value'] for x in entry['aliases']}
            entry['aliases'] += [x for x in base['aliases'] if x['value'] not in seen]
            entry['accounts'] = sorted(set(entry['accounts']) | set(base['accounts']))
            if p.get('is_owner'):
                entry['name'] = '本人'
        people[keys[0]] = entry
        carried += 1

out = Path(a.out) if a.out else corpus / 'roster.json'
out.write_text(json.dumps({'note': 'Seed roster. status=confirmed entries are owner fixed points; seed entries may be revised with evidence.',
                           'source': {'corpus': str(corpus), 'prior': a.prior}, 'people': list(people.values())}, ensure_ascii=False, indent=1))
print(json.dumps({'people': len(people), 'carried_from_prior': carried,
                  'confirmed': sum(p['status'] == 'confirmed' for p in people.values())}, ensure_ascii=False))

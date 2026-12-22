"""Relabel behavior instances with the merged network and split them into rule partitions.

  prepare_rule_inputs.py --resolved resolved.json --knowledge knowledge.json --corpus DIR --out-dir rules/work
      [--groups "伴侣,配偶,家人=R1;朋友,同学,相识=R2;*=R3"] [--assign S01:behavior:3=R2 ...] [--hints 5]
Each instance gets the merged person (direct-chat counterpart when the scan left it empty), relations, closeness
(dyad first), its conversation and dates. Partition follows the first group matching the merged relation types, then
the scan's category text; --assign overrides both. Partitions only split the work; rules may still apply across them.
coverage_hints lists the conversations in a partition with the most owner messages, and their instance counts.
"""
import argparse, collections, json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--resolved', required=True)
ap.add_argument('--knowledge', required=True)
ap.add_argument('--corpus', required=True)
ap.add_argument('--out-dir', required=True)
ap.add_argument('--groups', default='伴侣,配偶,家人=R1;同事,上下级,合作对象,服务提供者=R3;朋友,同学=R2;*=R3')
ap.add_argument('--assign', nargs='*', default=[])
ap.add_argument('--hints', type=int, default=5)
a = ap.parse_args()

res = json.loads(Path(a.resolved).read_text())
kn = json.loads(Path(a.knowledge).read_text())
owner = kn['owner']
alias = kn.get('merge', {}).get('post_merge', {})
fix = lambda x: alias.get(x, x) if x else x
people = {fix(p['id']): {'id': fix(p['id']), 'display_name': p['name'], 'accounts': p.get('accounts', []), 'relation_to_owner': [],
                         'closeness': p.get('roster_closeness', '')} for p in res['people']}
people.update({p['id']: p for p in kn['people']})
dyads = {y['person']: y for y in kn.get('dyads', [])}
relation_claims = collections.defaultdict(list)
for claim in kn.get('claims', []):
    if claim.get('kind') != 'relation' or owner not in (claim.get('subject'), claim.get('object')):
        continue
    counterpart = claim.get('object') if claim.get('subject') == owner else claim.get('subject')
    relation_claims[fix(counterpart)].append({key: claim.get(key) for key in
        ('id', 'subject', 'object', 'predicate', 'value', 'status', 'question', 'time')})
corpus = Path(a.corpus)
directory = json.loads((corpus / 'directory.json').read_text())
convs = {c['id']: c for c in directory['conversations']}
owner_count = {c: v.get('owner_messages', 0) for c, v in convs.items()}
by_account = {acc: pid for pid, p in people.items() for acc in p.get('accounts', [])}
by_scan_ref = {ref: fix(p['id']) for p in res['people'] for ref in p.get('scan_refs', [])}
msgs = {}
for line in (corpus / 'messages.jsonl').open():
    m = json.loads(line)
    msgs[m['id']] = (m['conversation_id'], m['time'][:10])

groups, default = [], None
for part in a.groups.split(';'):
    types, name = part.split('=')
    if types.strip() == '*':
        default = name.strip()
    else:
        groups.append(([t.strip() for t in types.split(',')], name.strip()))
assign = dict(x.split('=') for x in a.assign)

def partition(item, rel_types, category):
    if item in assign:
        return assign[item]
    for source in (rel_types, [category]):
        for types, name in groups:
            if any(t in s for s in source for t in types):
                return name
    return default

def conv_info(cid):
    c = convs.get(cid, {})
    return {'id': cid, 'title': c.get('title', cid), 'kind': c.get('kind', ''), 'members': len(c.get('members', []))}

parts = collections.defaultdict(list)
for b in res['behavior']:
    item = f"{b['scan']}:behavior:{b['idx']}"
    located = [msgs[e['message_id']] for e in b.get('evidence', []) if e['message_id'] in msgs]
    cid = collections.Counter(c for c, _ in located).most_common(1)[0][0] if located else ''
    pid = b.get('person')
    pid = fix(pid if pid in people else by_scan_ref.get(f"{b['scan']}:{pid}", pid))
    if not pid and convs.get(cid, {}).get('kind') == 'direct':
        pid = by_account.get(cid)
    p = people.get(pid, {}) if pid else {}
    rels = p.get('relation_to_owner', [])
    out = {'item': item, 'scanner_category': b.get('relation_category', ''), 'closeness_scanner': b.get('closeness', ''),
           'setting': b.get('setting', ''), 'situation': b.get('situation', ''), 'operation': b.get('operation', ''),
           'person': pid if p else None, 'person_name': p.get('display_name', ''), 'person_relations': rels,
           'person_closeness': (dyads.get(pid) or {}).get('closeness') or p.get('closeness', ''), 'exclusive': b.get('exclusive', False),
           'conversation': conv_info(cid) if cid else {}, 'dates': sorted({d for _, d in located}), 'evidence': b.get('evidence', [])}
    parts[partition(item, [r['type'] for r in rels], out['scanner_category'])].append(out)

outdir = Path(a.out_dir)
outdir.mkdir(parents=True, exist_ok=True)
for name, items in sorted(parts.items()):
    pids = sorted({i['person'] for i in items if i['person']})
    ppl = [{'id': x, 'display_name': people[x].get('display_name', ''), 'relations': people[x].get('relation_to_owner', []),
            'closeness': people[x].get('closeness', ''), 'dyad': dyads.get(x),
            'relation_claims': relation_claims[x],
            'relation_context': {'pending_claim_ids': [c['id'] for c in relation_claims[x] if c['status'] == 'needs_owner'],
                'card_labels_alone_are_owner_confirmation': False,
                'observed_behavior_alone_confirms_reporting_line': False,
                'note': '行为观察与角色确定性分别记录；待确认的管理关系不是已确认的汇报线，基于该角色的泛化仍属暂定。'}}
           for x in pids if x in people]
    per_conv = collections.Counter(i['conversation'].get('id') for i in items if i['conversation'])
    person_of = {i['conversation']['id']: (i['person'], i['person_name']) for i in items if i['conversation'] and i['conversation'].get('kind') == 'direct'}
    hints = [{**{k: v for k, v in conv_info(c).items() if k != 'members'}, 'conversation': c, 'owner_messages': owner_count[c], 'instances': per_conv[c],
              'person': person_of.get(c, (None, ''))[0], 'person_name': person_of.get(c, (None, ''))[1]}
             for c in sorted(per_conv, key=lambda c: -owner_count[c])[:a.hints]]
    for h in hints:
        h.pop('id', None)
    (outdir / f'{name}.input.json').write_text(json.dumps({'partition': name, 'owner': owner, 'people': ppl, 'behavior': items, 'coverage_hints': hints}, ensure_ascii=False, indent=1))
    print(name, len(items), 'items', len(ppl), 'people')

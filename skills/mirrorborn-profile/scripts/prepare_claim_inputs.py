"""Split merged scan items into consolidation partitions.

  prepare_claim_inputs.py --resolved resolved.json --partition partition.json --out-dir merge/work
      [--owner-parts 2 | --owner-groups "P1=习惯与做事方式,兴趣与话题偏好,健康,地点与出行;P2=*"]
partition.json is the main agent's judgment: {person_id: partition} grouping other people by social circle (a
partner's family and friends together, one workplace together, ...), grown from seeds along between-others
relations. The owner's own facts are split by dimension: thematically with --owner-groups (`*` takes the remaining
dimensions), else into --owner-parts partitions of similar size (P1..Pn). Name people partitions after these. Each other person's facts and dyad go to their partition; an
owner relation goes to the other person's partition; a between-others relation goes to the `from` person's
partition. Every person in a partition's relations is listed in `people` (out-of-partition ones as context).
Exits 1 if a person with items has no partition.
Incremental run: --existing <base knowledge.json> adds `existing_claims` to each partition: the current claims
(not merged away or superseded) about its in-partition people, or for an owner partition the owner's facts in its
dimensions. They are read-only context so a delta item can be matched to, merge into or supersede them.
"""
import argparse, collections, json, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--resolved', required=True)
ap.add_argument('--partition', required=True)
ap.add_argument('--out-dir', required=True)
ap.add_argument('--owner-parts', type=int, default=2)
ap.add_argument('--owner-prefix', default='P', help='Owner-bin namespace; use a distinct prefix if social partitions overlap')
ap.add_argument('--allow-owner-social-overlap', action='store_true',
                help='Explicitly combine an owner bin with a same-named social partition')
ap.add_argument('--owner-groups')
ap.add_argument('--existing', help='base knowledge.json of an incremental run; adds existing_claims per partition')
a = ap.parse_args()
res = json.loads(Path(a.resolved).read_text())
assign = json.loads(Path(a.partition).read_text())
owner = res['owner']
people = {p['id']: p for p in res['people']}

dims = collections.Counter(f['dimension'] for f in res['facts'] if f['subject'] == owner)
owner_bins = [{'name': f'{a.owner_prefix}{i + 1}', 'dims': [], 'n': 0} for i in range(a.owner_parts)]
for dim, n in dims.most_common():
    b = min(owner_bins, key=lambda b: b['n'])
    b['dims'].append(dim); b['n'] += n
dim_part = {d: b['name'] for b in owner_bins for d in b['dims']}
if a.owner_groups:
    groups = [g.split('=') for g in a.owner_groups.split(';')]
    rest = next((n.strip() for n, ds in groups if ds.strip() == '*'), groups[-1][0].strip())
    named = {d.strip(): n.strip() for n, ds in groups if ds.strip() != '*' for d in ds.split(',')}
    dim_part = {d: named.get(d, rest) for d in dims}
    owner_bins = [{'name': n.strip(), 'dims': sorted(d for d, p in dim_part.items() if p == n.strip())} for n, _ in groups]
collisions = set(dim_part.values()) & set(assign.values())
if res.get('people_items'):
    collisions |= {owner_bins[0]['name']} & set(assign.values())
if collisions and not a.allow_owner_social_overlap:
    print(json.dumps({'owner_social_partition_name_collisions': sorted(collisions),
        'resolution': 'Use --owner-prefix or distinct explicit --owner-groups names; source items were not written.'}))
    sys.exit(1)

parts = collections.defaultdict(lambda: {'facts': [], 'relations': [], 'dyads': [], 'people_items': [], 'people': set()})
missing = collections.Counter()


def place(pid):
    if pid not in assign:
        missing[pid] += 1
        return None
    return assign[pid]


for i, f in enumerate(res['facts']):
    item = {'item': f"{f['scan']}:facts:{f['idx']}", **{k: v for k, v in f.items() if k not in ('scan', 'idx')}}
    p = dim_part[f['dimension']] if f['subject'] == owner else place(f['subject'])
    if p:
        parts[p]['facts'].append(item); parts[p]['people'].add(f['subject'])
        # A relationship experience's other person and anyone the fact mentions must be resolvable
        # in this partition (as context when they live elsewhere).
        parts[p]['people'] |= {x for x in [f.get('object'), *(f.get('mentions') or [])] if x in people}
for r in res['relations']:
    item = {'item': f"{r['scan']}:relations:{r['idx']}", **{k: v for k, v in r.items() if k not in ('scan', 'idx')}}
    p = place(r['to'] if r['from'] == owner else r['from'])
    if p:
        parts[p]['relations'].append(item); parts[p]['people'] |= {r['from'], r['to']}
for y in res['dyads']:
    item = {'item': f"{y['scan']}:dyads:{y['idx']}", **{k: v for k, v in y.items() if k not in ('scan', 'idx')}}
    p = place(y['person'])
    if p:
        parts[p]['dyads'].append(item); parts[p]['people'].add(y['person'])
for row in res.get('people_items', []):
    # Scan summaries are an investigation entrypoint, not source quotations.
    # Give each source-bound person/about item exactly one accountable home.
    item = {'item': f"{row['scan']}:people:{row['idx']}",
            **{k: v for k, v in row.items() if k not in ('scan', 'idx')}}
    p = owner_bins[0]['name'] if row['subject'] == owner else place(row['subject'])
    if p:
        parts[p]['people_items'].append(item); parts[p]['people'].add(row['subject'])
for pid, p in assign.items():
    parts[p]['people'].add(pid)

if missing:
    print(json.dumps({'unassigned_people': dict(missing)}, ensure_ascii=False))
    sys.exit(1)
EXISTING_KEYS = ('id', 'kind', 'subject', 'object', 'predicate', 'value', 'dimension', 'topics', 'time', 'status')
existing = []
if a.existing:
    base = json.loads(Path(a.existing).read_text(encoding='utf-8'))
    existing = [c for c in base['claims'] if not c.get('merged_into') and not c.get('superseded_by')]
owner_part_names = {b['name'] for b in owner_bins}
rest_part = rest if a.owner_groups else None      # dimensions not named in --owner-groups


def existing_for(name, members):
    rows = []
    for c in existing:
        if name in owner_part_names:
            mine = c['subject'] == owner and c['kind'] == 'fact' and dim_part.get(c['dimension'], rest_part) == name
        else:
            mine = (c['subject'] in members or (c['subject'] == owner and c.get('object') in members))
        if mine:
            rows.append({k: c[k] for k in EXISTING_KEYS if c.get(k) not in (None, '', [])})
    return rows


out = Path(a.out_dir)
out.mkdir(parents=True, exist_ok=True)
for name in sorted(parts):
    d = parts[name]
    ppl = [{**people[x], 'in_partition': x == owner or assign.get(x) == name}
           for x in sorted(d['people'] | {owner}) if x in people]
    extra = {'existing_claims': existing_for(name, {p['id'] for p in ppl if p['in_partition'] and p['id'] != owner})} if a.existing else {}
    (out / f'{name}.input.json').write_text(json.dumps({'partition': name, 'owner': owner, 'people': ppl, 'facts': d['facts'],
                                                       'relations': d['relations'], 'dyads': d['dyads'],
                                                       'people_items': d['people_items'], **extra,
                                                       # Any canonical person may be mentioned, wherever they live.
                                                       'known_people': [{'id': x, 'name': people[x].get('name') or people[x].get('display_name', '')}
                                                                        for x in sorted(people)]}, ensure_ascii=False, indent=1))
    print(name, {k: len(d[k]) for k in ('facts', 'relations', 'dyads', 'people_items')}, 'people', len(ppl))
print(json.dumps({'owner_dimensions': {b['name']: b['dims'] for b in owner_bins}}, ensure_ascii=False))

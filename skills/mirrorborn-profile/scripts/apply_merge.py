"""Apply the main agent's person-merge decisions to all scan files.

Deterministic: every scan person ref and roster ID is mapped to one canonical person; relations, facts, dyads,
behavior and mentions are rewritten to canonical IDs with scan provenance. Judgment lives in the decisions file:

{"groups": [{"refs": ["p_...", "S07:key", ...], "name": "...", "accounts_add": [], "aliases_remove": [], "note": ""}],
 "mentions": {"<message_id>|<term>": "<ref or canonical id or null>"}}

Unlisted scan people map to their resolved_to roster ID, else to a new canonical person of their own.
"""
import argparse, glob, hashlib, json, re, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--scans', required=True)
ap.add_argument('--roster', required=True)
ap.add_argument('--decisions', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

roster = {p['person_id']: p for p in json.loads(Path(a.roster).read_text())['people']}
owner = next(pid for pid, p in roster.items() if p.get('status') == 'owner')
scans = {Path(f).stem: json.loads(Path(f).read_text()) for f in sorted(glob.glob(f'{a.scans}/*.json'))}
dec = json.loads(Path(a.decisions).read_text())
problems = []

parent = {}
canonical_scan_refs = {}
def find(x):
    while parent.setdefault(x, x) != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
def union(x, y):
    rx, ry = find(x), find(y)
    if rx != ry:
        priority = lambda ref: {'owner': 3, 'confirmed': 2}.get(roster.get(ref, {}).get('status'), 1 if ref in roster else 0)
        if priority(ry) > priority(rx):
            rx, ry = ry, rx
        parent[ry] = rx

def norm_ref(ref, sid=None):
    ref = (ref or '').strip()
    if not ref:
        return None
    if ref in ('me', 'owner', 'self', owner):
        return owner
    if ref in roster:
        return ref
    if ref.startswith(('p_', 'n_')):
        ref = re.match(r'[pn]_[0-9a-f]{12}', ref).group(0) if re.match(r'[pn]_[0-9a-f]{12}', ref) else ref
        if ref in canonical_scan_refs and ref not in roster:
            return canonical_scan_refs[ref]
        if ref not in roster:
            problems.append(f'unknown roster id {ref} in {sid}')
        return ref
    if ref.startswith('new:') and sid:
        return f'{sid}:{ref[4:]}'
    if ':' in ref and ref.split(':', 1)[0] in scans:
        return ref
    if sid:
        return f'{sid}:{ref}'
    problems.append(f'unparseable ref {ref}')
    return None

scan_people = {}
scan_person_indices = {}
for sid, s in scans.items():
    for idx, p in enumerate(s.get('people', [])):
        r = f'{sid}:{p["key"]}'
        scan_people[r] = (sid, p)
        scan_person_indices[r] = idx
        canonical_scan_refs['n_' + hashlib.sha1(r.encode()).hexdigest()[:12]] = r
        find(r)
for r, (sid, p) in scan_people.items():
    if p.get('resolved_to'):
        union(norm_ref(p['resolved_to'], sid), r)
for pid in roster:
    find(pid)
group_meta = {}
for g in dec.get('groups', []):
    refs = [norm_ref(x) for x in g['refs']]
    for x in refs:
        if x not in parent:
            problems.append(f'decision ref not found: {x}')
            find(x)
    for x in refs[1:]:
        union(refs[0], x)
    group_meta[id(g)] = (refs, g)

def canon_id(root):
    if root in roster or root.startswith('p_'):
        return root
    cid = 'n_' + hashlib.sha1(root.encode()).hexdigest()[:12]
    if cid in roster:
        problems.append(f'new person {root} collides with roster id {cid}; resolve it to that id')
    return cid

members = {}
for x in list(parent):
    members.setdefault(find(x), set()).add(x)
meta_by_root = {}
for refs, g in group_meta.values():
    meta_by_root[find(refs[0])] = g

def cid_of(ref, sid):
    r = norm_ref(ref, sid)
    if r is None:
        return None
    if r not in parent:
        problems.append(f'{sid}: dangling ref {ref}')
        return None
    return canon_id(find(r))

def scoped_alias(alias, sid):
    result = {**alias, 'from': sid}
    for field in ('used_by', 'relative_to'):
        value = alias.get(field)
        # Role words and literal names/group/conversation scopes are not person
        # references. In particular, "self" belongs to the alias's subject,
        # not automatically to the graph owner.
        explicit = isinstance(value, str) and (value in roster or value in canonical_scan_refs
            or value.startswith('new:') or re.fullmatch(r'[pn]_[0-9a-f]{12}', value)
            or ':' in value and value.split(':', 1)[0] in scans)
        if not explicit:
            continue
        reference = value
        if value.startswith('new:'):
            standard, literal = f'{sid}:{value[4:]}', f'{sid}:{value}'
            if standard in parent and literal in parent and find(standard) != find(literal):
                problems.append(f'{sid}: ambiguous alias {field} ref {value}: {standard} or {literal}')
                continue
            if standard not in parent and literal in parent:
                reference = literal
        resolved = cid_of(reference, sid)
        if resolved is not None:
            result[field] = resolved
    return result

people = {}
for root, ms in members.items():
    cid = canon_id(root)
    rids = sorted(m for m in ms if m in roster)
    srefs = sorted(m for m in ms if m in scan_people)
    g = meta_by_root.get(root, {})
    base = roster.get(root) or {}
    # A relationship may follow a parenthetical qualifier: stripping at '(' turns
    # "Alex (colleague)'s wife" into Alex, conflating two different people.
    name = g.get('name') or base.get('name') or (scan_people[srefs[0]][1]['label'].strip() if srefs else root)
    accounts, aliases, abouts = [], [], []
    for rid in rids:
        accounts += roster[rid].get('accounts', [])
        for al in roster[rid].get('aliases', []):
            aliases.append(scoped_alias(al, rid))
    accounts += g.get('accounts_add', [])
    for r in srefs:
        sid, p = scan_people[r]
        accounts += p.get('accounts', [])
        for al in p.get('aliases', []):
            aliases.append(scoped_alias(al, sid))
        abouts.append({'scan': sid, 'idx': scan_person_indices[r], 'key': p['key'],
            'label': p['label'], 'about': p.get('about', ''), 'message_ids': p.get('message_ids', [])})
    drop = set(g.get('aliases_remove', []))
    aliases = [x for x in aliases if x.get('value') and x['value'] not in drop]
    statuses = [roster[r].get('status') for r in rids]
    people[cid] = {'id': cid, 'name': name, 'roster_ids': rids, 'scan_refs': srefs,
                   'status': 'owner' if owner in rids else ('confirmed' if 'confirmed' in statuses else (statuses[0] if statuses else 'new')),
                   'accounts': sorted(set(accounts)), 'aliases': aliases, 'abouts': abouts,
                   'roster_relation_to_owner': sorted({x for r in rids for x in roster[r].get('relation_to_owner', [])}),
                   'roster_closeness': next((roster[r].get('closeness') for r in rids if roster[r].get('closeness')), ''),
                   'roster_summary': [roster[r].get('summary', '') for r in rids if roster[r].get('summary')],
                   'merge_note': g.get('note', '')}

out = {'owner': owner, 'people': sorted(people.values(), key=lambda p: p['id']), 'relations': [], 'facts': [], 'dyads': [],
       'behavior': [], 'mentions': [], 'roster_issues': [], 'coverage': [],
       'people_items': [{**about, 'subject': person['id'], 'evidence': []}
           for person in people.values() for about in person['abouts'] if about.get('about', '').strip()]}
mention_over = dec.get('mentions', {})
for sid, s in scans.items():
    for i, r in enumerate(s.get('relations', [])):
        out['relations'].append({**r, 'from': cid_of(r['from'], sid), 'to': cid_of(r['to'], sid), 'scan': sid, 'idx': i})
    for i, f in enumerate(s.get('facts', [])):
        out['facts'].append({**f, 'subject': cid_of(f['subject'], sid), 'scan': sid, 'idx': i})
    for i, d in enumerate(s.get('dyads', [])):
        out['dyads'].append({**d, 'person': cid_of(d['person'], sid), 'scan': sid, 'idx': i})
    for i, b in enumerate(s.get('behavior', [])):
        out['behavior'].append({**b, 'person': cid_of(b.get('person'), sid) if b.get('person') else None, 'scan': sid, 'idx': i})
    for i, m in enumerate(s.get('mentions', [])):
        k = f'{m.get("message_id")}|{m.get("term")}'
        target = mention_over[k] if k in mention_over else m.get('resolved_to')
        alts = []
        for alt in m.get('alternatives') or []:
            try:
                # Alternatives may contain a literal people.key, including a key
                # that itself starts "new:". Resolve this spelling only here;
                # primary resolved refs retain their strict existing contract.
                if alt.startswith('new:'):
                    standard, literal = f'{sid}:{alt[4:]}', f'{sid}:{alt}'
                    if standard in parent and literal in parent and find(standard) != find(literal):
                        problems.append(f'{sid}: ambiguous alternative ref {alt}: {standard} or {literal}')
                        alts.append(alt)
                        continue
                    if standard not in parent and literal in parent:
                        alts.append(cid_of(literal, sid))
                        continue
                alts.append(cid_of(alt, sid) if (alt.startswith(('p_', 'n_', 'new:')) or alt.split(':', 1)[0] in scans) else alt)
            except Exception:
                alts.append(alt)
        out['mentions'].append({**m, 'resolved_to': cid_of(target, sid) if target else None, 'alternatives': alts,
                                'overridden': k in mention_over, 'scan': sid, 'idx': i})
    out['roster_issues'] += [{'scan': sid, **(x if isinstance(x, dict) else {'issue': x})} for x in s.get('roster_issues', [])]
    out['coverage'] += [{'scan': sid, **c} for c in s.get('coverage', [])]
out['problems'] = sorted(set(problems))
Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({'people': len(people), 'roster_ids': len(roster), 'merged_roster_groups': sum(len(p['roster_ids']) > 1 for p in people.values()),
                  'new_people': sum(not p['roster_ids'] for p in people.values()), **{k: len(out[k]) for k in ('relations', 'facts', 'dyads', 'behavior', 'mentions')},
                  'problems': len(out['problems'])}, ensure_ascii=False))
for p in out['problems'][:40]:
    print(' -', p, file=sys.stderr)

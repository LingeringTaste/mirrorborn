"""Render one offline relationship overview and per-person 2x2 detail grid.
Neighbor inspection stays in the top-right cell; explicit drill changes the subject.

  render_graph_view.py --knowledge knowledge.json --corpus DIR --out view.html
Deterministic; evidence is looked up in the corpus by message ID.
"""
import argparse, hashlib, json
from profile_composition import compose_rule_packages
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--knowledge', required=True)
ap.add_argument('--corpus', required=False, default=None)
ap.add_argument('--out', required=True)
a = ap.parse_args()
k = json.loads(Path(a.knowledge).read_text(encoding='utf-8'))
corpus = Path(a.corpus) if a.corpus else None
directory = json.loads((corpus / 'directory.json').read_text(encoding='utf-8')) if (corpus and (corpus / 'directory.json').exists()) else {'owner': '', 'accounts': {}}
owner_acct = directory.get('owner', '')
need = set()
def collect(evs):
    for e in evs or []:
        need.add(e.get('message_id'))
for c in k['claims']:
    collect(c.get('evidence'))
for d in k['dyads']:
    collect(d.get('evidence')); collect((d.get('warmth') or {}).get('evidence'))
for r in k['rules']:
    for example in r.get('examples', []):
        if example.get('mode')=='dialogue':
            collect(example.get('dialogue'))
        elif 'query' in example or 'response' in example:
            collect(example.get('query')); collect(example.get('response'))
        else:
            collect([example])
    collect(r.get('counterexamples'))
for q in k['queue']:
    collect(q.get('evidence'))
def collect_life(value):
    if isinstance(value, dict):
        if value.get('message_id') and 'quote' in value: collect([value])
        for child in value.values(): collect_life(child)
    elif isinstance(value, list):
        for child in value: collect_life(child)

for person in k['people']:
    collect_life(person.get('life_sources', {}))
    for episode in (person.get('trajectory_profile') or {}).get('episodes', []):
        need.update(episode.get('source_message_ids', []))
        collect(episode.get('evidence'))
msgs = {}
if corpus and (corpus / 'messages.jsonl').exists():
    for line in open(corpus / 'messages.jsonl', encoding='utf-8'):
        m = json.loads(line)
        if m['id'] in need:
            msgs[m['id']] = m

def speaker(m):
    if m['author_id'] == owner_acct:
        return '本人'
    acc = directory['accounts'].get(m['author_id'], {})
    # Identity review must not use a proposed merged name as its own evidence.
    return acc.get('remark') or acc.get('nick') or m['author_id'] or '系统／未署名'

def ev(evs):
    out = []
    for e in evs or []:
        m = msgs.get(e.get('message_id'))
        out.append({'id': e.get('message_id'), 'q': e.get('quote', ''), 'role': e.get('role', 'supports'), 'person': e.get('person', ''),
                    't': m['time'][:16] if m else '', 'who': speaker(m) if m else '', 'ctx': (m['text'][:160] if m else '')})
    return out

def rule_projection(r):
    fields = ('id', 'title', 'principle', 'claims', 'subject_person_id', 'applies_to', 'operation', 'register', 'form',
              'profile_layer', 'relationship_kind', 'variation_basis', 'refines_rule_id', 'replaces_claim_ids', 'composed_from', 'relationship_principles', 'guards', 'observed_with', 'group_observed', 'generalization', 'dyad', 'lexicon', 'note', 'partition')
    result = {key: r.get(key) for key in fields}
    result['examples'] = []
    result['ex'] = []
    for example in r.get('examples', []):
        if example.get('mode')=='dialogue':
            dialogue=ev(example.get('dialogue'))
            result['examples'].append({**example,'dialogue':dialogue})
            result['ex'].extend(dialogue)
        elif 'query' in example or 'response' in example:
            query, response = ev(example.get('query')), ev(example.get('response'))
            result['examples'].append({**example, 'query': query, 'response': response})
            result['ex'].extend(query + response)
        else:
            result['ex'].extend(ev([example]))
    result['cx'] = ev(r.get('counterexamples'))
    return result

def trajectory_projection(t):
    if not t:
        return None
    result = dict(t)
    result['episodes'] = []
    for episode in t.get('episodes', []):
        item = dict(episode)
        item['messages'] = [dict(id=m['id'], time=m['time'], who=speaker(m), text=m['text'],
                                 owner=m['author_id'] == owner_acct, type=m['type'], reply=m.get('reply'))
                            for mid in episode.get('source_message_ids', []) if (m := msgs.get(mid))]
        result['episodes'].append(item)
    return result

def life_projection(source):
    if not source: return None
    result = dict(source)
    for group in ('routines', 'threads', 'commitments', 'owner_calibrations', 'excluded_historical_events'):
        result[group] = [{**item, 'ev': ev(item.get('evidence'))} for item in source.get(group, [])]
    return result

def identity_summary(person):
    summary = person.get('summary', '')
    if not k.get('profile_composition'):
        return summary
    return '\n\n'.join(part for part in summary.split('\n\n')
                        if not part.startswith(('说话方式：', '我与她的相处：')))

data = {'owner': k['owner'],
        'snapshot': hashlib.sha256(json.dumps(k, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20],
        'person_notes': k.get('person_notes', []),
        'owner_feedback': k.get('owner_feedback', []),
        'people': [{'id': p['id'], 'name': p['name'], 'display': p['display_name'], 'aliases': p['aliases'], 'rel': p['relation_to_owner'],
                    'close': p['closeness'], 'summary': identity_summary(p), 'merged': p['merged_from'], 'accounts': p['accounts'],
                    'owner': p['is_owner'], 'adjust': p.get('adjustments', []), 'note': p.get('merge_note', ''), 'reference': p.get('reference'), 'life_sources': life_projection(p.get('life_sources')), 'trajectory': trajectory_projection(p.get('trajectory_profile'))} for p in k['people']],
        'claims': [{'id': c['id'], 'kind': c['kind'], 's': c['subject'], 'o': c.get('object'), 'pred': c['predicate'], 'value': c.get('value', ''),
                    'dir': c.get('direction', ''), 'dim': c.get('dimension', ''), 'basis': c.get('basis', ''), 'src': c.get('source', ''),
                    'mod': c.get('modality', ''), 'time': c.get('time', {}), 'status': c['status'], 'q': c.get('question', ''),
                    'note': c.get('note', ''), 'men': c.get('mentions', []), 'topics': c.get('topics', []), 'ev': ev(c.get('evidence')),
                    'rolled_into': c.get('rolled_into'), 'rolled_from': c.get('rolled_from', []), 'pinned': bool(c.get('pinned'))} for c in k['claims']],
        'dyads': [{**{x: d.get(x) for x in ('person', 'closeness', 'registers', 'teasing', 'private_lexicon', 'active_periods', 'address', 'chat_signals')},
                   'warmth': {**d['warmth'], 'ev': ev(d['warmth'].get('evidence'))} if d.get('warmth') else None,
                   'ev': ev(d.get('evidence'))[:6]} for d in k['dyads']],
        'rules': [rule_projection(r) for r in k['rules']],
        'queue': [{**q, 'ev': ev(q.get('evidence'))} for q in k['queue']],
        'flags': k.get('identity_flags', []), 'warmth_scale': k.get('warmth_scale', []), 'warmth_min_owner': k.get('warmth_min_owner')}
# Runtime and graph use the same selection/composition. Pool identical projected
# packages so a common principle is not copied into every person's embedded data.
if k.get('profile_composition'):
    dyad_of = {d['person']: d for d in k['dyads']}
    pool, refs = {}, {}
    for person in k['people']:
        pid = person['id']
        selected = compose_rule_packages(
            k['rules'], pid,
            relation_types=[r['type'] for r in person.get('relation_to_owner', [])],
            closeness=dyad_of.get(pid, {}).get('closeness') or person.get('closeness') or None,
            owner_id=k['owner'],
        )
        refs[pid] = []
        for rule in selected:
            projected = rule_projection(rule)
            digest = hashlib.sha256(json.dumps(projected, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            pool.setdefault(digest, projected)
            refs[pid].append(digest)
    data['profileRulePool'] = pool
    data['profileRuleRefs'] = refs
    data['profileComposition'] = k['profile_composition']
html = (Path(__file__).resolve().parent.parent / 'assets' / 'graph_view.html').read_text(encoding='utf-8')
if html.count('/*DATA*/null') != 1:
    raise ValueError('Review template must contain exactly one data placeholder')
template_sha256 = hashlib.sha256(html.encode('utf-8')).hexdigest()
html = html.replace('</head>', f'<meta name="profile-template-sha256" content="{template_sha256}">\n</head>', 1)
Path(a.out).write_text(html.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/')), encoding='utf-8')
print(json.dumps({'people': len(data['people']), 'claims': len(data['claims']), 'rules': len(data['rules']), 'queue': len(data['queue']),
                  'evidence_messages': len(msgs), 'composed_packages': len(data.get('profileRulePool', {})), 'composed_people': len(data.get('profileRuleRefs', {})), 'template_sha256': template_sha256}, ensure_ascii=False))

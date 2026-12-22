"""Verify the naming-and-warmth outputs and write them into knowledge.json.

  apply_naming.py --knowledge merge/knowledge.json --corpus DIR --naming naming [--out merge/knowledge.json] [--check]

Per dyad: `chat_signals` (code-computed direct-chat signals, for every direct chat), `warmth` (level, label, reason, evidence; only
when the owner has enough messages) and `address` (how the owner calls the person in their
direct chat: terms with counts and shares, or none; group-chat address terms; words never used while the person is
in the audience). Per person: `reference` (how the owner names them when they are absent: a default plus terms per
direct listener and per group, with counts, and whether a naming rule explains it). Adds the kinship naming rule when it is observed with at least two listeners. Owner lexicon entries that
the counts show are never used to the person's face move to `lexicon_removed_by_naming`. Counts are kept;
shares are derived. Several readings of the same dyad (`out/warmth-NN.json`, `out/warmth-NN.r2.json`, ...)
are combined by taking the lower median level. Re-running replaces earlier naming fields. Exits 1 on problems.
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

LISTENER_KIN = re.compile(r'^(你|阿姨|叔叔|嫂子|姐夫|大爷|大妈|伯伯|伯母|婶|妈妈|爸爸)')
SELF_KIN = re.compile(r'^(我|妈妈|爸爸|老妈|老爸|女朋友|妹子|对象|老婆|媳妇)')
WARMTH_SCALE = [{'level': 1, 'label': '冷淡省力', 'meaning': '一段对话里只给最少的回应：一个字、一个表情或“好/嗯”；不接话、不追问，对话常停在本人这里。'},
                {'level': 2, 'label': '平淡', 'meaning': '回应完整但就事论事：短句，少有笑声、表情、语气词；很少延伸话题，事情说完就停。'},
                {'level': 3, 'label': '正常', 'meaning': '有来有往：会接话、追问一两句，偶尔笑、开玩笑或发表情，话题能自然延续几轮；很少主动讲自己的日常和情绪。'},
                {'level': 4, 'label': '比较热络', 'meaning': '投入明显：愿意多说，常笑、打趣、捧场或鼓励，主动把话题往下带，也会分享自己的事；语气词和表情明显多，但亲昵和情绪坦露不算常见。'},
                {'level': 5, 'label': '很热情亲昵', 'meaning': '情绪很满、很亲昵：主动报备自己在哪、在干嘛、今天怎样，随口关心对方；常用昵称、撒娇、叠词、语气词，坦露情绪和想念，常连发几条。消息短也算，日常琐事里带着亲昵就是投入。'}]
LEVELS = {x['level']: x['label'] for x in WARMTH_SCALE}
RULE_ID = 'N_kinship_naming'
norm = lambda s: re.sub(r'\s+', '', s or '')

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--knowledge', required=True)
ap.add_argument('--corpus', required=True)
ap.add_argument('--naming', required=True)
ap.add_argument('--out')
ap.add_argument('--check', action='store_true', help='verify only')
ap.add_argument('--address-min', type=int, default=3)
ap.add_argument('--address-share', type=float, default=0.15)
a = ap.parse_args()
k = json.loads(Path(a.knowledge).read_text())
corpus, nd = Path(a.corpus), Path(a.naming)
owner_acct = json.loads((corpus / 'directory.json').read_text())['owner']
messages = {}
for line in open(corpus / 'messages.jsonl', encoding='utf-8'):
    m = json.loads(line); messages[m['id']] = m
people = {p['id']: p for p in k['people']}
problems = []

hits, warm_in = [], {}
for f in sorted(nd.glob('hits-*.input.json')):
    hits += json.loads(f.read_text())['hits']
for f in sorted(nd.glob('warmth-*.input.json')):
    for d in json.loads(f.read_text())['dyads']:
        warm_in[d['person']] = d
resolved, warmth, readings = {}, {}, {}
for f in sorted((nd / 'out').glob('*.json')):
    o = json.loads(f.read_text())
    for r in o.get('hits', []):
        resolved[r['i']] = r
    for w in o.get('warmth', []):
        readings.setdefault(w['person'], []).append(w)
for pid, ws in readings.items():
    ok = [w for w in ws if w.get('level') in LEVELS]
    if len(ok) < len(ws):
        problems.append(f"warmth {pid}: bad level {[w.get('level') for w in ws]}")
    if ok:
        mid = sorted(w['level'] for w in ok)[(len(ok) - 1) // 2]
        warmth[pid] = {**next(w for w in ok if w['level'] == mid), 'readings': [w['level'] for w in ok]}
for h in hits:
    r = resolved.get(h['i'])
    if not r:
        problems.append(f"hit {h['i']}: not resolved"); continue
    if r.get('use') not in ('address', 'mention', 'other'):
        problems.append(f"hit {h['i']}: bad use {r.get('use')}")
    if r.get('referent') != 'none' and r.get('referent') not in h['candidates']:
        problems.append(f"hit {h['i']}: referent {r.get('referent')} not a candidate")
for pid, d in warm_in.items():
    w = warmth.get(pid)
    if not w:
        problems.append(f'warmth {pid}: missing'); continue
    if w.get('level') not in LEVELS:
        problems.append(f"warmth {pid}: bad level {w.get('level')}")
    for e in w.get('evidence', []):
        m = messages.get(e.get('message_id'))
        if not m or m['author_id'] != owner_acct or m['conversation_id'] != d['conversation_id'] or norm(e.get('quote')) not in norm(m['text']):
            problems.append(f"warmth {pid}: evidence not a verbatim owner quote in this chat: {e.get('message_id')}")
if problems or a.check:
    print(json.dumps({'problems': problems[:50], 'count': len(problems), 'hits': len(hits), 'resolved': len(resolved), 'warmth': len(warmth)}, ensure_ascii=False, indent=1))
    sys.exit(1 if problems else 0)

neighbors = defaultdict(set)
for c in k['claims']:
    if c['kind'] == 'relation' and c.get('object'):
        neighbors[c['subject']].add(c['object']); neighbors[c['object']].add(c['subject'])
family = {pid for pid, p in people.items() if any(r.get('type') in ('家人', '伴侣', '配偶') for r in p.get('relation_to_owner', []))}
forms = defaultdict(Counter)
kept, seen = [], set()
for h in hits:
    r = resolved[h['i']]
    if r['referent'] == 'none' or r['use'] == 'other':
        continue
    key = (h['conversation'], h['message_id'], r['referent'], h['term'].lower())
    if key in seen:
        continue
    seen.add(key); forms[h['term'].lower()][h['term']] += 1
    kept.append({**h, 'referent': r['referent'], 'use': r['use']})
canon = lambda t: forms[t.lower()].most_common(1)[0][0]
face, group_face, present = defaultdict(Counter), defaultdict(Counter), defaultdict(set)
ref, ref_msgs, group_title = defaultdict(lambda: defaultdict(Counter)), defaultdict(list), {}
for h in kept:
    t, x = canon(h['term']), h['referent']
    if x in h['audience']:
        present[x].add(t.lower())
        if h['use'] == 'address':
            (face if h['listener'] == x else group_face)[x][t] += 1
    elif h['use'] == 'mention':
        where = h['listener'] or 'group:' + h['conversation']
        group_title[where] = h.get('group', '')
        ref[x][where][t] += 1
        ref_msgs[(x, where, t)].append(h['message_id'])

def rule_of(x, listener, term):
    if not listener.startswith('group:') and x in neighbors[listener] and LISTENER_KIN.match(term): return 'listener_relation'
    if x in family and SELF_KIN.match(term): return 'owner_relation'
    return ''

for p in people.values():
    p.pop('reference', None)
for x, per in ref.items():
    free, listeners, rows, groups = Counter(), defaultdict(set), [], []
    for y, c in sorted(per.items(), key=lambda kv: -sum(kv[1].values())):
        top = c.most_common(1)[0][0]
        rule = rule_of(x, y, top)
        terms = [{'value': t, 'count': n} for t, n in c.most_common()]
        if y.startswith('group:'):
            groups.append({'group': group_title[y], 'conversation': y[6:], 'terms': terms, 'rule': rule})
        else:
            rows.append({'listener': y, 'terms': terms, 'rule': rule})
        for t, n in c.items():
            if not rule_of(x, y, t):
                free[t] += n; listeners[t].add(y)
    default = max(free, key=lambda t: (len(listeners[t]), free[t])) if free else ''
    for row in rows + groups:
        row['exception'] = bool(default) and not row['rule'] and row['terms'][0]['value'] != default
    people[x]['reference'] = {'default': {'value': default, 'count': free[default], 'listeners': len(listeners[default])} if default else None,
                              'by_listener': rows, 'in_groups': groups}

dyads = {d['person']: d for d in k['dyads']}
sig_file = nd / 'dyad-signals.json'
sig_all = json.loads(sig_file.read_text()) if sig_file.exists() else {'min_owner': None, 'dyads': list(warm_in.values())}
chat_signals = {x['person']: x['signals'] for x in sig_all['dyads'] if x['person'] in people}
owner_msgs = {pid: s['owner_messages'] for pid, s in chat_signals.items()}
for pid in sorted(set(owner_msgs) | set(face) | set(group_face)):
    if pid not in dyads:
        dyads[pid] = {'person': pid, 'closeness': people[pid].get('closeness', ''), 'registers': [], 'teasing': '', 'private_lexicon': [],
                      'active_periods': [], 'evidence': [], 'from_items': [], 'note': 'created by apply_naming', 'partition': 'naming'}
        k['dyads'].append(dyads[pid])
for pid, d in dyads.items():
    d.pop('address', None); d.pop('warmth', None); d.pop('chat_signals', None)
    if pid in chat_signals:
        d['chat_signals'] = chat_signals[pid]
    c, n = face.get(pid, Counter()), owner_msgs.get(pid)
    if n is None and not c and not group_face.get(pid):
        continue
    total = sum(c.values())
    none = total < a.address_min or (n and total / n < 0.01)
    used = {t.lower() for t in c}
    p = people[pid]
    plain = re.sub(r'（.*?）', '', p.get('display_name') or p['name']).lower()
    owner_alias = {v for al in p.get('aliases', []) if al.get('used_by') in ('owner', 'me', k['owner'])
                   for v in re.split(r'\s*[/／、]\s*', al['value']) if re.fullmatch(r'[\u4e00-\u9fff]{2,4}|[A-Za-z]{2,}', v)}
    told = {t for y in ref.get(pid, {}) for t in ref[pid][y]}
    never = {}
    for t in sorted(told | owner_alias):
        if t.lower() not in used and t.lower() not in present[pid] and t.lower() != plain and not SELF_KIN.match(t) and not LISTENER_KIN.match(t):
            never.setdefault(t.lower(), {'value': t, 'why': '只在 TA 不在场时用过' if t in told else '记为本人叫法，但 TA 在场时没用过'})
    banned = set(never)
    d['private_lexicon'] = d.get('private_lexicon', []) + d.pop('lexicon_removed_by_naming', [])
    keep, removed = [], []
    for item in d['private_lexicon']:
        parts = {x.lower() for x in re.split(r'\s*[/／、]\s*', item.get('value', '') if isinstance(item, dict) else str(item))}
        owner_term = not isinstance(item, dict) or item.get('used_by') in ('owner', 'me', k['owner'], '本人', '')
        (removed if owner_term and parts and parts <= banned else keep).append(item)
    d['private_lexicon'] = keep
    if removed:
        d['lexicon_removed_by_naming'] = removed
    d['address'] = {'none': bool(none), 'counted': total, 'owner_messages': n,
                    'terms': [{'value': t, 'count': m, 'share': round(m / total, 2), 'preferred': not none and m / total >= a.address_share} for t, m in c.most_common()],
                    'in_groups': [{'value': t, 'count': m} for t, m in group_face.get(pid, Counter()).most_common()],
                    'never': list(never.values())}
    if pid in warmth:
        w = warmth[pid]
        d['warmth'] = {'level': w['level'], 'label': LEVELS[w['level']], 'reason': w.get('reason', ''),
                       'readings': w['readings'], 'evidence': w.get('evidence', [])}

k['rules'] = [r for r in k['rules'] if r.get('id') != RULE_ID]
covered = [(x, y, t) for (x, y, t) in ref_msgs if not y.startswith('group:') and rule_of(x, y, t)]
ruled_listeners = {y for _, y, _ in covered}
if len(ruled_listeners) >= 2:
    examples = []
    for x, y, t in covered[:6]:
        mid = ref_msgs[(x, y, t)][0]; text = messages[mid]['text']; at = text.find(t)
        examples.append({'message_id': mid, 'quote': text[max(0, at - 12):at + len(t) + 12].strip(), 'person': y})
    k['rules'].append({'id': RULE_ID, 'title': '提到对方或自己的家人、伴侣时，按相对关系称呼，不叫名字',
                       'applies_to': {'relation_types': ['任意'], 'closeness': ['任意'], 'setting': '任意', 'situation': '聊天里要提到对方的家人或伴侣，或者自己的家人或伴侣'},
                       'operation': '对方的家人或伴侣按对方的关系叫（阿姨、叔叔、嫂子、你女朋友）；自己的家人或伴侣按和自己的关系叫（我妈、我爸、我女朋友）。',
                       'register': [], 'form': '', 'guards': '有明确的专门叫法时（见对方卡片里的称呼）用专门叫法。',
                       'examples': examples, 'counterexamples': [], 'observed_with': sorted(ruled_listeners), 'group_observed': False,
                       'generalization': 'multi_person', 'dyad': '', 'lexicon': [], 'from_items': [], 'extra_evidence': '',
                       'note': f'apply_naming：{len(covered)} 组（被提到的人、听的人、叫法）由这条覆盖。', 'partition': 'naming'})
k['warmth_scale'] = WARMTH_SCALE
k['warmth_min_owner'] = sig_all.get('min_owner')
Path(a.out or a.knowledge).write_text(json.dumps(k, ensure_ascii=False, indent=1))
print(json.dumps({'kept_hits': len(kept), 'address_dyads': sum(1 for d in dyads.values() if d.get('address')),
                  'address_named': sum(1 for d in dyads.values() if d.get('address') and not d['address']['none']),
                  'warmth': sum(1 for d in dyads.values() if d.get('warmth')), 'referenced_people': len(ref),
                  'exceptions': sum(r['exception'] for x in ref for r in people[x]['reference']['by_listener']),
                  'kinship_rule': len(ruled_listeners) >= 2}, ensure_ascii=False))

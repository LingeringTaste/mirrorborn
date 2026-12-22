"""Verify the behavior-frequency outputs and write behavior statistics into knowledge.json.

  apply_behavior.py --knowledge merge/knowledge.json --corpus DIR --behavior behavior [--out merge/knowledge.json] [--check]

Experimental estimates from build-only chats: warmth level, then person, then shared topic offsets.
The pilot's permutation and chronological tests were exploratory; see eval/references/metrics.md for
the lineage and validation requirements. This script fits statistics, not a significance test.
Day volume factors are descriptive and are not consumed by the current runtime.

- Each dyad gets `behavior`: per direct-chat session the share the owner answered and started, the
  distribution of how many messages the owner sends in a row (1, 2, 3, 4+), the shares of sessions with an emoji,
  laughter or a question, and the shares of the owner's replies (runs) with an emoji or laughter (`*_reply`). Each estimate is shrunk towards the person's warmth level, which is shrunk towards everyone.
- The owner's person entry gets `behavior`: the same statistics per warmth level and overall, topic offsets
  (a message-count ratio and shifts in emoji, laughter and questions), and day volume factors (messages that day
  divided by the median for weekdays or weekends).
- Each rule with a check gets `frequency`: how often its situation came up in the sample and how often the owner
  followed it (partial counts half). `rate` is set only from five occurrences on.
Exits 1 on problems.
"""
import argparse, json, re, statistics, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from behavior_inputs import load, sessions

TOPICS = ['事务安排', '工作技术', '购物交易', '约饭约局', '闲聊分享', '亲昵日常', '情绪倾诉', '求助咨询', '问候寒暄']
FOLLOWED = {'照做': 1, '部分': .5, '没照做': 0}
TEXT = ('文本', '引用回复')
LAUGH = re.compile(r'哈{2,}|hh+|233|笑死|lol', re.I)
EMOJI = re.compile(r'\[[^\[\]]{1,6}\]|[\U0001F300-\U0001FAFF\u2600-\u27BF]')
QUES = re.compile(r'([？?]|[吗呢么嘛])\s*$')
SHARES = ('reply', 'start', 'emoji', 'laugh', 'question')
K_SESSIONS, K_RUNS, K_TOPIC, MIN_OCC = 8, 15, 20, 5

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--knowledge', required=True); ap.add_argument('--corpus', required=True); ap.add_argument('--behavior', required=True)
ap.add_argument('--out'); ap.add_argument('--check', action='store_true', help='verify only')
a = ap.parse_args()
k = json.loads(Path(a.knowledge).read_text()); bd = Path(a.behavior); problems = []
accounts = {acc: p['id'] for p in k['people'] if p['id'] != k['owner'] for acc in p.get('accounts') or []}
owner, by = load(Path(a.corpus)); ss = sessions(owner, by, accounts)
known = {s['id'] for s in ss}

topics = {}
for f in sorted(bd.glob('topics-*.input.json')):
    want = [s['id'] for s in json.loads(f.read_text())['sessions']]
    out = f.with_name(f.name.replace('.input.json', '.json'))
    if not out.exists(): problems.append(f'missing {out.name}'); continue
    got = {x['id']: x for x in json.loads(out.read_text())['sessions']}
    for sid in want:
        x = got.get(sid)
        if not x: problems.append(f'{out.name}: no label for {sid}')
        elif x.get('topic') not in TOPICS: problems.append(f'{out.name}: bad topic for {sid}: {x.get("topic")}')
        else: topics[sid] = x['topic']
    problems += [f'{out.name}: unknown session {sid}' for sid in got if sid not in want]
checks = {}
for f in sorted((bd / 'rules').glob('*.input.json')):
    rid = f.name[:-len('.input.json')]; out = f.with_name(rid + '.json')
    if not out.exists(): problems.append(f'missing rules/{out.name}'); continue
    x = json.loads(out.read_text()); labels = {s['label'] for s in json.loads(f.read_text())['sessions']}
    for o in x.get('occurrences', []):
        if o.get('followed') not in FOLLOWED: problems.append(f'rules/{out.name}: bad followed {o.get("followed")}')
        if o.get('session') not in labels: problems.append(f'rules/{out.name}: unknown session {o.get("session")}')
    checks[rid] = (x, len(labels))
if problems:
    print('\n'.join(problems[:50]) + (f'\n... {len(problems)} problems' if len(problems) > 50 else '')); sys.exit(1)
if a.check: print(json.dumps({'topics': len(topics), 'rule_checks': len(checks)})); sys.exit(0)

warmth = {d['person']: (d.get('warmth') or {}).get('level') or 0 for d in k['dyads']}
rows = []
for s in ss:
    ms = s['messages']; own = [m for m in ms if m['author_id'] == owner]
    peer = len(ms) - len(own)
    row = {'id': s['id'], 'person': s['person'], 'level': warmth.get(s['person'], 0), 'topic': topics.get(s['id']), 'peer': peer, 'answered': int(bool(own))}
    if own:
        texts = [m['text'] for m in own if m['type'] in TEXT and m.get('text')]
        runs, cur = [], []
        for m in ms + [None]:
            if m is not None and m['author_id'] == owner: cur.append(m); continue
            if cur: runs.append(cur); cur = []
        said = lambda run, rx: any(rx.search(x['text']) for x in run if x['type'] in TEXT and x.get('text'))
        row['run_emoji'] = [int(said(r, EMOJI)) for r in runs]; row['run_laugh'] = [int(said(r, LAUGH)) for r in runs]
        runs = [len(r) for r in runs]
        row.update(start=int(ms[0]['author_id'] == owner), runs=runs, emoji=int(any(EMOJI.search(t) for t in texts)),
                   laugh=int(any(LAUGH.search(t) for t in texts)), question=int(any(QUES.search(t) for t in texts)))
    rows.append(row)


def estimate(rs, prior=None):
    """Shares per session and the run-length distribution, shrunk towards `prior`."""
    out = {'sessions': sum(1 for r in rs if r['answered'])}
    for key in SHARES:
        vals = [r['answered'] for r in rs if r['peer']] if key == 'reply' else [r[key] for r in rs if r['answered']]
        base = prior[key] if prior else (statistics.mean(vals) if vals else 0)
        k_ = K_SESSIONS if prior else 0
        out[key] = round((sum(vals) + k_ * base) / (len(vals) + k_), 3) if vals or k_ else base
    for key in ('emoji', 'laugh'):
        vals = [x for r in rs for x in r.get('run_' + key) or []]
        base = prior[key + '_reply'] if prior else (statistics.mean(vals) if vals else 0)
        k_ = K_RUNS if prior else 0
        out[key + '_reply'] = round((sum(vals) + k_ * base) / (len(vals) + k_), 3) if vals or k_ else base
    counts = [0, 0, 0, 0]
    for r in rs:
        for n in r.get('runs') or []: counts[min(n, 4) - 1] += 1
    total = sum(counts); base = prior['messages'] if prior else ([c / total for c in counts] if total else [1, 0, 0, 0])
    k_ = K_RUNS if prior else 0
    out['messages'] = [round((c + k_ * b) / (total + k_), 3) for c, b in zip(counts, base)] if total + k_ else base
    return out


everyone = estimate(rows)
by_level = defaultdict(list); by_person = defaultdict(list)
for r in rows: by_level[r['level']].append(r); by_person[r['person']].append(r)
levels = {lv: estimate(rs, everyone) for lv, rs in by_level.items()}
person = {p: estimate(rs, levels[rs[0]['level']]) for p, rs in by_person.items()}
mean_run = lambda e: sum((i + 1) * p for i, p in enumerate(e['messages']))

acc = defaultdict(lambda: defaultdict(list))
for r in rows:
    if not r['answered'] or not r['topic']: continue
    e = person[r['person']]
    if r['runs']: acc[r['topic']]['messages'].append(statistics.mean(min(n, 4) for n in r['runs']) / mean_run(e))
    for key in ('emoji', 'laugh', 'question'): acc[r['topic']][key].append(r[key] - e[key])
topic_offsets = {}
for t in TOPICS:
    v = acc.get(t)
    if not v: continue
    n = len(v['emoji'])
    topic_offsets[t] = {'sessions': n, 'messages': round((sum(v['messages']) + K_TOPIC) / (len(v['messages']) + K_TOPIC), 3),
                        **{key: round(sum(v[key]) / (n + K_TOPIC), 3) for key in ('emoji', 'laugh', 'question')}}

volume = defaultdict(int)
for line in open(Path(a.corpus) / 'messages.jsonl', encoding='utf-8'):
    m = json.loads(line)
    if m.get('author_id') == owner: volume[(datetime.fromisoformat(m['time']) - timedelta(hours=5)).date()] += 1
days = {}
for name, weekend in (('weekday', False), ('weekend', True)):
    v = [n for d, n in volume.items() if (d.weekday() >= 5) == weekend]
    if v: med = statistics.median(v); days[name] = sorted(round(n / med, 2) for n in v)

for d in k['dyads']:
    d.pop('behavior', None)
    if d['person'] in person: d['behavior'] = person[d['person']]
for p in k['people']:
    if p['id'] == k['owner']:
        p['behavior'] = {'overall': everyone, 'levels': {str(lv): e for lv, e in sorted(levels.items())}, 'topics': topic_offsets, 'days': days}
for r in k['rules']:
    r.pop('frequency', None)
    if r['id'] not in checks: continue
    x, sampled = checks[r['id']]; occ = x.get('occurrences', [])
    f = {'sampled_sessions': sampled, 'occurrences': len(occ), 'followed': sum(o['followed'] == '照做' for o in occ),
         'partial': sum(o['followed'] == '部分' for o in occ)}
    if len(occ) >= MIN_OCC: f['rate'] = round(sum(FOLLOWED[o['followed']] for o in occ) / len(occ), 3)
    for key in ('why_not', 'note'):
        if x.get(key): f[key] = x[key]
    r['frequency'] = f
Path(a.out or a.knowledge).write_text(json.dumps(k, ensure_ascii=False, indent=1))
print(json.dumps({'sessions': len(rows), 'labelled': len(topics), 'dyads_with_behavior': sum(1 for d in k['dyads'] if 'behavior' in d),
                  'rules_with_rate': sum(1 for r in k['rules'] if 'rate' in r.get('frequency', {})), 'topics': list(topic_offsets)}, ensure_ascii=False))

"""Collect naming candidates and warmth signals for the naming-and-warmth pass.

  naming_candidates.py --knowledge merge/knowledge.json --corpus DIR --out-dir naming [--batch 80] [--min-owner 20] [--sample-lines 800]

Deterministic. Over every direct chat with a known person and every group where the owner speaks, it finds the
owner's messages that contain a person's alias, name or a common kinship/address word, and writes them as hits
for sub-agents to resolve (who is meant; addressing someone present or mentioning someone). Each hit carries its
audience: the direct counterpart, or the known members of the group. For every direct chat it computes contact
frequency (days with an owner message per week since the chat began, a frequency label, share of sessions the owner
started) apart from in-conversation energy signals (owner messages per session, reply speed, length, laughter, emoji,
particles); warmth inputs carry only the energy signals plus a reading sample.
Outputs: hits-NN.input.json, warmth-NN.input.json, summary.json.
"""
import argparse, json, re, statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

KIN = ['我妈', '我爸', '我老妈', '我老爸', '妈妈', '爸爸', '老妈', '老爸', '你妈', '你爸', '你妈妈', '你爸爸', '阿姨', '叔叔',
       '嫂子', '姐夫', '我哥', '我姐', '你哥', '你姐', '女朋友', '我女朋友', '你女朋友', '男朋友', '你男朋友', '老婆', '我老婆',
       '你老婆', '媳妇', '我媳妇', '你媳妇', '对象', '我对象', '你对象', '妹子', '我妹子', '兄弟', '大哥', '老哥', '宝宝', '宝贝',
       '老板', '老师', '博士', '学姐', '学长', '师兄', '师姐']
TOO_SHORT = {'我们', '你们', '大家', '同学', '亲', '哥', '姐', '宝', '妈', '爸'}
TEXT = ('文本', '引用回复')
LAUGH = re.compile(r'哈{2,}|hh+|233|笑死|lol', re.I)
EMOJI = re.compile(r'\[[^\[\]]{1,6}\]|[\U0001F300-\U0001FAFF\u2600-\u27BF]')
PART = re.compile(r'[呀啦嘛呢哦噢嗷捏嘟滴吖哇耶~～]')
EXCL = re.compile(r'[!！]')

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--knowledge', required=True)
ap.add_argument('--corpus', required=True)
ap.add_argument('--out-dir', required=True)
ap.add_argument('--batch', type=int, default=80)
ap.add_argument('--min-owner', type=int, default=20, help='owner messages needed for a warmth reading')
ap.add_argument('--sample-lines', type=int, default=800, help='chats up to this many lines (sessions with owner messages) are given whole; longer ones are sampled evenly over time')
a = ap.parse_args()
k = json.loads(Path(a.knowledge).read_text())
corpus = Path(a.corpus)
directory = json.loads((corpus / 'directory.json').read_text())
owner_acct = directory['owner']
people = {p['id']: p for p in k['people'] if not p.get('is_owner') and p['id'] != k['owner']}
acct = {x: pid for pid, p in people.items() for x in p.get('accounts', [])}
name = lambda pid: people[pid]['display_name'] or people[pid]['name']
neighbors = defaultdict(set)
for c in k['claims']:
    if c['kind'] == 'relation' and c['subject'] in people and c.get('object') in people:
        neighbors[c['subject']].add(c['object']); neighbors[c['object']].add(c['subject'])
family = {pid for pid, p in people.items() if any(r.get('type') in ('家人', '伴侣', '配偶') for r in p.get('relation_to_owner', []))}

terms = defaultdict(set)
for pid, p in people.items():
    values = {v.strip() for al in p.get('aliases', []) for v in re.split(r'\s*[/／、]\s*', al['value'])} | {p.get('name') or '', p.get('display_name') or ''}
    values |= {re.sub(r'（.*?）|\(.*?\)', '', v).strip() for v in values}
    for v in sorted(values):
        if len(v) >= 2 and v not in TOO_SHORT and not re.fullmatch(r'[\W\d_]+', v):
            terms[v].add(pid)
for v in KIN:
    terms.setdefault(v, set())
latin = lambda v: re.fullmatch(r'[A-Za-z0-9 ._-]+', v)
pattern = {v: re.compile(r'(?<![A-Za-z])' + re.escape(v) + r'(?![A-Za-z])', re.I) if latin(v) else re.compile(re.escape(v)) for v in terms}

direct = {c['id']: acct[c['id']] for c in directory['conversations'] if c['kind'] == 'direct' and c['id'] in acct}
groups = {c['id']: (c.get('title') or c['id'], sorted({acct[x] for x in c.get('members', []) if x in acct}))
          for c in directory['conversations'] if c['kind'] == 'group' and c.get('owner_messages')}
by_conv = defaultdict(list)
corpus_end = ''
for line in open(corpus / 'messages.jsonl', encoding='utf-8'):
    m = json.loads(line)
    corpus_end = max(corpus_end, m['time'])
    if m['conversation_id'] in direct or m['conversation_id'] in groups:
        by_conv[m['conversation_id']].append(m)

def describe(pid):
    p = people[pid]
    rel = '、'.join(r.get('label') or r.get('type', '') for r in p.get('relation_to_owner', []))
    return {'id': pid, 'name': name(pid), 'about': ((rel + '；') if rel else '') + (p.get('summary') or '')[:80]}

def line_of(m):
    who = '本人' if m['author_id'] == owner_acct else (name(acct[m['author_id']]) if m['author_id'] in acct else '群友') if m['conversation_id'] in groups else '对方'
    body = m['text'] if m['type'] in TEXT else f"[{m['type']}]"
    return f"{m['time'][5:16]} {who}：{body[:120]}".replace('\n', ' ')

hits = []
for conv in list(direct) + list(groups):
    listener = direct.get(conv)
    audience = [listener] if listener else groups[conv][1]
    ms = sorted(by_conv[conv], key=lambda m: m['time'])
    for i, m in enumerate(ms):
        if m['author_id'] != owner_acct or m['type'] not in TEXT:
            continue
        context_rows = ms[max(0, i - 4):i + 2]
        present = {}
        if not listener:
            for row in context_rows:
                pid = acct.get(row['author_id'])
                if pid and abs((datetime.fromisoformat(row['time']) - datetime.fromisoformat(m['time'])).total_seconds()) <= 2 * 3600:
                    present.setdefault(pid, []).append(row['id'])
        effective_audience = sorted(set(audience) | set(present))
        found = [v for v in terms if pattern[v].search(m['text'])]
        found = [v for v in found if not any(v != w and v in w for w in found)]
        for v in found:
            cand = set(terms[v])
            if not cand or len(cand) > 1 or v in KIN:
                cand |= {n for x in effective_audience for n in neighbors[x]} | family | set(effective_audience)
            hits.append({'conversation': conv, 'setting': '私聊' if listener else '群聊',
                         'group': '' if listener else groups[conv][0], 'listener': listener or '', 'audience': effective_audience,
                         'message_id': m['id'], 'term': v,
                         'ambiguous': len(terms[v]) != 1 or v in KIN,
                         'text': m['text'][:400], 'context': [line_of(x) for x in context_rows],
                         'candidates': sorted(cand)})
            additional = {pid: mids for pid, mids in present.items() if pid not in audience}
            if additional:
                hits[-1]['audience_source_messages'] = additional

FREQUENCY = [(4, '几乎每天'), (1.5, '每周几次'), (0.5, '大约每周'), (0.15, '每月几次'), (0, '偶尔')]
ENERGY = ('owner_per_session_median', 'reply_median_min', 'owner_len_median', 'short_share', 'laughter', 'emoji', 'particles', 'exclamation')

def signals(ms):
    own = [m for m in ms if m['author_id'] == owner_acct]
    txt = [m['text'] for m in own if m['type'] in TEXT]
    ts = lambda m: datetime.fromisoformat(m['time']).timestamp()
    sessions, cur = [], []
    for m in ms:
        if cur and ts(m) - ts(cur[-1]) > 6 * 3600:
            sessions.append(cur); cur = []
        cur.append(m)
    sessions += [cur] if cur else []
    replies = [(ts(b) - ts(x)) / 60 for x, b in zip(ms, ms[1:]) if x['author_id'] != owner_acct and b['author_id'] == owner_acct and ts(b) - ts(x) < 6 * 3600]
    talk = [sum(1 for m in x if m['author_id'] == owner_acct) for x in sessions]
    days = len({m['time'][:10] for m in own})
    weeks = max(1, (datetime.fromisoformat(corpus_end) - datetime.fromisoformat(ms[0]['time'])).days / 7) if ms else 1
    per_week = round(days / weeks, 2)
    rate = lambda rx: round(sum(1 for t in txt if rx.search(t)) / len(txt), 3) if txt else 0
    return {'owner_messages': len(own), 'other_messages': len(ms) - len(own), 'sessions': len(sessions),
            'owner_started_share': round(sum(1 for s in sessions if s[0]['author_id'] == owner_acct) / len(sessions), 2) if sessions else None,
            'reply_median_min': round(statistics.median(replies), 1) if replies else None,
            'owner_len_median': statistics.median(len(t) for t in txt) if txt else None,
            'short_share': round(sum(1 for t in txt if len(t) <= 6) / len(txt), 2) if txt else None,
            'laughter': rate(LAUGH), 'emoji': rate(EMOJI), 'particles': rate(PART), 'exclamation': rate(EXCL),
            'owner_per_session_median': statistics.median(t for t in talk if t) if any(talk) else None,
            'active_days': days, 'active_days_per_week': per_week,
            'frequency': next(label for floor, label in FREQUENCY if per_week >= floor),
            'first': ms[0]['time'][:10] if ms else '', 'last': ms[-1]['time'][:10] if ms else ''}, sessions

def sample(sessions, budget):
    ss = [s for s in sessions if any(m['author_id'] == owner_acct for m in s)]
    if sum(len(s) for s in ss) <= budget:
        return [[f"{m['id']} " + line_of(m) for m in s] for s in ss], True
    fill = lambda group, cap: sum(min(len(s), cap) for s in group)
    per = max((c for c in range(1, max(len(s) for s in ss) + 1) if fill(ss, c) <= budget), default=1)
    picked = ss
    if per < 20:
        per, n = 20, len(ss)
        while n > 1 and fill(picked := [ss[round(i * (len(ss) - 1) / (n - 1))] for i in range(n)], per) > budget:
            n -= 1
    return [[f"{m['id']} " + line_of(m) for m in s[:per]] for s in picked], False

warmth, every = [], []
for conv, pid in direct.items():
    ms = sorted(by_conv[conv], key=lambda m: m['time'])
    sig, sessions = signals(ms)
    every.append({'person': pid, 'conversation_id': conv, 'signals': sig})
    if sig['owner_messages'] >= a.min_owner:
        warmth.append({'person': pid, 'name': name(pid), 'conversation_id': conv, 'signals': {x: sig[x] for x in ENERGY}, **dict(zip(('reading_sample', 'reading_complete'), sample(sessions, a.sample_lines)))})

out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
for f in list(out.glob('hits-*.input.json')) + list(out.glob('warmth-*.input.json')):
    f.unlink()
for i in range(len(hits)):
    hits[i]['i'] = i
listed = lambda hs: sorted({c for h in hs for c in h['candidates']} | {x for h in hs for x in h['audience']})
for n, start in enumerate(range(0, len(hits), a.batch)):
    part = hits[start:start + a.batch]
    (out / f'hits-{n + 1:02d}.input.json').write_text(json.dumps({'people': [describe(p) for p in listed(part)], 'hits': part}, ensure_ascii=False, indent=1))
for n, start in enumerate(range(0, len(warmth), 6)):
    (out / f'warmth-{n + 1:02d}.input.json').write_text(json.dumps({'dyads': warmth[start:start + 6]}, ensure_ascii=False, indent=1))
(out / 'dyad-signals.json').write_text(json.dumps({'min_owner': a.min_owner, 'dyads': every}, ensure_ascii=False, indent=1))
summary = {'direct_chats': len(direct), 'groups': len(groups), 'hits': len(hits), 'group_hits': sum(1 for h in hits if h['setting'] == '群聊'), 'ambiguous': sum(h['ambiguous'] for h in hits),
           'hit_files': -(-len(hits) // a.batch), 'warmth_dyads': len(warmth), 'warmth_files': -(-len(warmth) // 6)}
(out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1))
print(json.dumps(summary, ensure_ascii=False))

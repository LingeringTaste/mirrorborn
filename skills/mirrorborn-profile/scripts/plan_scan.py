"""Plan scan assignments that cover every conversation the owner speaks in.

  plan_scan.py --corpus DIR --out plan.json [--cap-chars 75000] [--prefix S] [--include-silent]
Size is the rendered text length. Conversations larger than the cap are split into contiguous ranges of message
indexes (as used by `chat_reader.py read --start`), then all units are packed first-fit-decreasing into assignments
of at most the cap. Conversations where the owner never speaks are listed under `silent` (a later light pass for
people and relations) unless --include-silent packs them too.
"""
import argparse, collections, json, math
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--corpus', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--cap-chars', type=int, default=75000)
ap.add_argument('--prefix', default='S')
ap.add_argument('--include-silent', action='store_true')
a = ap.parse_args()
corpus = Path(a.corpus)
d = json.loads((corpus / 'directory.json').read_text())
sizes = collections.defaultdict(list)
for line in (corpus / 'messages.jsonl').open():
    m = json.loads(line)
    sizes[m['conversation_id']].append(len(m['text']) + 30)

units, silent = [], []
for c in d['conversations']:
    s = sizes[c['id']]
    entry = {'conversation_id': c['id'], 'title': c['title'], 'kind': c['kind']}
    if not c['owner_messages'] and not a.include_silent:
        silent.append({**entry, 'messages': len(s), 'chars': sum(s)})
        continue
    parts = max(1, math.ceil(sum(s) / a.cap_chars))
    target, start, acc = sum(s) / parts, 0, 0
    for i, n in enumerate(s):
        acc += n
        if acc >= target * (len([u for u in units if u['conversation_id'] == c['id']]) + 1) and i + 1 < len(s) and parts > 1:
            units.append({**entry, 'range': [start, i + 1], 'chars': sum(s[start:i + 1])})
            start = i + 1
    units.append({**entry, 'range': [start, len(s)], 'chars': sum(s[start:])})

bins = []
for u in sorted(units, key=lambda u: -u['chars']):
    for b in bins:
        if b['chars'] + u['chars'] <= a.cap_chars:
            b['units'].append(u); b['chars'] += u['chars']
            break
    else:
        bins.append({'units': [u], 'chars': u['chars']})
assignments = [{'id': f'{a.prefix}{i + 1:02d}', 'chars': b['chars'], 'units': b['units']} for i, b in enumerate(bins)]
plan = {'corpus': str(corpus), 'cap_chars': a.cap_chars, 'assignments': assignments, 'silent': silent,
        'totals': {'assignments': len(assignments), 'conversations': len({u['conversation_id'] for u in units}),
                   'chars': sum(u['chars'] for u in units), 'silent_conversations': len(silent), 'silent_chars': sum(x['chars'] for x in silent)}}
Path(a.out).write_text(json.dumps(plan, ensure_ascii=False, indent=1))
print(json.dumps(plan['totals'], ensure_ascii=False))

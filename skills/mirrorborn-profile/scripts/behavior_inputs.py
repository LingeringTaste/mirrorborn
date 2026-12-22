"""Prepare the behavior-frequency step: direct-chat sessions for topic labelling, and per rule a sample
of sessions with the people it was observed with, for counting how often the owner actually follows it.

  behavior_inputs.py --knowledge merge/knowledge.json --corpus DIR --out behavior [--batch 20] [--rule-sessions 30] [--max-chars 16000]

Writes `sessions.json` (every direct-chat session the owner or the other side spoke in, keyed by its first message id),
`topics-NN.input.json` (batches of sessions the owner took part in) and `rules/<rule id>.input.json`. Sessions
split at a gap of two hours. A rule's sample leaves out sessions that contain its own examples.
"""
import argparse, json, random
from datetime import datetime
from pathlib import Path

GAP = 2 * 3600


def load(corpus):
    owner = json.loads((corpus / 'directory.json').read_text())['owner']
    convs = {c['id']: c for c in json.loads((corpus / 'directory.json').read_text())['conversations']}
    by = {}
    for line in open(corpus / 'messages.jsonl', encoding='utf-8'):
        m = json.loads(line)
        if not m.get('author_id') or convs.get(m['conversation_id'], {}).get('kind') != 'direct': continue
        m['ts'] = datetime.fromisoformat(m['time']).timestamp()
        by.setdefault(m['conversation_id'], []).append(m)
    return owner, by


def sessions(owner, by, accounts):
    out = []
    for cid, ms in by.items():
        if cid not in accounts: continue
        ms.sort(key=lambda m: m['ts']); cur = []
        for m in ms + [None]:
            if cur and (m is None or m['ts'] - cur[-1]['ts'] > GAP):
                out.append({'id': cur[0]['id'], 'conversation': cid, 'person': accounts[cid], 'messages': cur}); cur = []
            if m: cur.append(m)
    return out


def lines(s, owner, limit=40, width=100):
    return [('我' if m['author_id'] == owner else '对方') + '：' + (m.get('text') or f"[{m['type']}]").replace('\n', ' / ')[:width]
            for m in s['messages'][:limit]]


def example_source_ids(rule):
    """Both canonical query/response and explicitly archived flat evidence."""
    found = set()
    def walk(value):
        if isinstance(value, dict):
            if isinstance(value.get('message_id'), str):
                found.add(value['message_id'])
            for child in value.values(): walk(child)
        elif isinstance(value, list):
            for child in value: walk(child)
    walk(rule.get('examples', []))
    walk(rule.get('counterexamples', []))
    return found


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--knowledge', required=True); ap.add_argument('--corpus', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--batch', type=int, default=20); ap.add_argument('--rule-sessions', type=int, default=30)
    ap.add_argument('--max-chars', type=int, default=16000)
    a = ap.parse_args()
    k = json.loads(Path(a.knowledge).read_text()); out = Path(a.out); (out / 'rules').mkdir(parents=True, exist_ok=True)
    accounts = {acc: p['id'] for p in k['people'] if p['id'] != k['owner'] for acc in p.get('accounts') or []}
    owner, by = load(Path(a.corpus)); ss = sessions(owner, by, accounts)
    (out / 'sessions.json').write_text(json.dumps([{'id': s['id'], 'conversation': s['conversation'], 'person': s['person'],
        'start': s['messages'][0]['time'], 'messages': [m['id'] for m in s['messages']]} for s in ss], ensure_ascii=False))
    mine = [s for s in ss if any(m['author_id'] == owner for m in s['messages'])]
    for i in range(0, len(mine), a.batch):
        (out / f'topics-{i // a.batch + 1:02d}.input.json').write_text(json.dumps(
            {'sessions': [{'id': s['id'], 'lines': lines(s, owner)} for s in mine[i:i + a.batch]]}, ensure_ascii=False, indent=1))
    by_person = {}
    for s in mine:
        if any(m['author_id'] != owner for m in s['messages']) and len(s['messages']) >= 4: by_person.setdefault(s['person'], []).append(s)
    made = 0
    for r in k['rules']:
        skip = example_source_ids(r)
        pool = [s for p in r.get('observed_with') or [] for s in by_person.get(p, []) if not skip & {m['id'] for m in s['messages']}]
        random.Random(r['id']).shuffle(pool); chosen, size = [], 0
        for s in pool:
            text = '\n'.join(lines(s, owner, 80, 150)); label = f'S{len(chosen) + 1}'
            if size + len(text) > a.max_chars: continue
            chosen.append({'label': label, 'id': s['id'], 'start': s['messages'][0]['time'], 'lines': text.split('\n')}); size += len(text)
            if len(chosen) >= a.rule_sessions: break
        if not chosen: continue
        fields = ('id', 'title', 'applies_to', 'principle', 'claims', 'examples', 'guards') if 'principle' in r or 'claims' in r else ('id', 'title', 'applies_to', 'operation', 'register', 'form', 'guards')
        view = {f: r.get(f) for f in fields if r.get(f)}
        (out / 'rules' / f"{r['id']}.input.json").write_text(json.dumps({'rule': view, 'pool': len(pool), 'sessions': chosen}, ensure_ascii=False, indent=1))
        made += 1
    print(json.dumps({'sessions': len(ss), 'owner_sessions': len(mine), 'topic_batches': -(-len(mine) // a.batch), 'rule_inputs': made}, ensure_ascii=False))

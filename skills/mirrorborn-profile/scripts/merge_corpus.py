"""Combine a base corpus with a delta corpus from a downstream source (incremental run, step 1).

  merge_corpus.py --base <base run>/corpus --delta <delta corpus> --version V --out <new run>/corpus

Messages are joined by id: an id present in both must carry the same body (a different body fails; the source
must give new messages new ids). Within each conversation messages are ordered by time, base order kept for
ties. directory.json conversations and accounts are merged and their counts recomputed; the base roster is
copied (seed_roster --prior refreshes it later). Writes delta.json next to the corpus files:
{version, base_manifest, delta_manifest, new_ids, conversations} where new_ids are the delta messages that
were not already in the base. The delta corpus itself is what gets scanned; this merged corpus is what claims
are verified and rendered against.
"""
import argparse
import hashlib
import json
from pathlib import Path

KEYS = ('id', 'conversation_id', 'author_id', 'time', 'type', 'text', 'reply', 'mentions')


def read_messages(corpus):
    rows = []
    for line in (corpus / 'messages.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def body(m):
    return {k: m.get(k) for k in KEYS}


def merge(base, delta, version, out):
    base_rows, delta_rows = read_messages(base), read_messages(delta)
    base_dir = json.loads((base / 'directory.json').read_text(encoding='utf-8'))
    delta_dir = json.loads((delta / 'directory.json').read_text(encoding='utf-8'))
    if base_dir['owner'] != delta_dir['owner']:
        raise SystemExit(f"owner account differs: {base_dir['owner']} vs {delta_dir['owner']}")
    by_id = {m['id']: m for m in base_rows}
    new = []
    for m in delta_rows:
        old = by_id.get(m['id'])
        if old is None:
            by_id[m['id']] = m
            new.append(m)
        elif body(old) != body(m):
            raise SystemExit(f"message {m['id']} has a different body in the delta; new messages need new ids")
    order = {m['id']: i for i, m in enumerate(base_rows + new)}
    convs = {}
    for m in base_rows + new:
        convs.setdefault(m['conversation_id'], []).append(m)
    for rows in convs.values():
        rows.sort(key=lambda m: (m.get('time') or '', order[m['id']]))
    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'messages.jsonl', 'w', encoding='utf-8') as fh:
        for cid in list(dict.fromkeys(m['conversation_id'] for m in base_rows + new)):
            for m in convs[cid]:
                fh.write(json.dumps(m, ensure_ascii=False) + '\n')

    meta = {c['id']: dict(c) for c in base_dir['conversations']}
    for c in delta_dir['conversations']:
        merged = meta.setdefault(c['id'], dict(c))
        merged['members'] = sorted(set(merged.get('members') or []) | set(c.get('members') or []))
        for key in ('title', 'kind'):
            merged[key] = c.get(key) or merged.get(key)
    owner = base_dir['owner']
    for cid, rows in convs.items():
        m = meta.setdefault(cid, {'id': cid, 'title': cid, 'kind': 'group', 'members': []})
        times = sorted(r['time'] for r in rows if r.get('time') and not r['time'].startswith('0000'))
        m.update(messages=len(rows), owner_messages=sum(r.get('author_id') == owner for r in rows),
                 first=times[0] if times else m.get('first'), last=times[-1] if times else m.get('last'))
    accounts = {**base_dir.get('accounts', {})}
    for acc, info in delta_dir.get('accounts', {}).items():
        accounts[acc] = {**accounts.get(acc, {}), **info}
    directory = {**base_dir, 'conversations': sorted(meta.values(), key=lambda c: -c.get('messages', 0)), 'accounts': accounts}
    (out / 'directory.json').write_text(json.dumps(directory, ensure_ascii=False, indent=1), encoding='utf-8')

    base_manifest = json.loads((base / 'manifest.json').read_text(encoding='utf-8'))
    delta_manifest = json.loads((delta / 'manifest.json').read_text(encoding='utf-8'))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = {**base_manifest, 'adapter': 'merge_corpus', 'version': version, 'messages': sum(len(r) for r in convs.values()),
                'conversations': len(convs), 'owner_messages': sum(c['owner_messages'] for c in meta.values() if c['id'] in convs),
                'lineage': {'base': {'messages_sha256': sha(base / 'messages.jsonl'), 'manifest': base_manifest},
                            'delta': {'messages_sha256': sha(delta / 'messages.jsonl'), 'manifest': delta_manifest}}}
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
    if (base / 'roster.json').exists():
        (out / 'roster.json').write_text((base / 'roster.json').read_text(encoding='utf-8'), encoding='utf-8')
    report = {'version': version, 'base_messages': len(base_rows), 'delta_messages': len(delta_rows), 'new_ids': [m['id'] for m in new],
              'conversations': sorted({m['conversation_id'] for m in new})}
    (out / 'delta.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', type=Path, required=True)
    ap.add_argument('--delta', type=Path, required=True)
    ap.add_argument('--version', required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    r = merge(a.base, a.delta, a.version, a.out)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()

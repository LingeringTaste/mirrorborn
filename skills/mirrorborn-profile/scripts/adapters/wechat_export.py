"""WeChat adapter: turn a wechat-local-export `export/` directory into the agent reading corpus.

  wechat_export.py --export EXPORT_DIR --owner WXID --out CORPUS_DIR
      [--since YYYY-MM-DD] [--until 'YYYY-MM-DD[ HH:MM:SS]'] [--holdout-percent 12 --holdout-salt S] [--exclude-ids FILE]

Reads index.json, chats/*/chat.json and decrypted/contact/contact.db (remarks, nicknames, group nicknames, members).
Writes messages.jsonl, directory.json and manifest.json for scripts/chat_reader.py. Only direct and group chats are
kept (official accounts are dropped). Authored text has obvious secrets masked; other message types are rendered from
their export summary. Reply links resolve to the quoted message when it is in the corpus; @mentions resolve against
the group's member names.

Holdout: whole conversation-days are withheld by a salted hash (plus a 30-minute guard band around them) so that an
evaluation set can be built later; withheld text never enters the corpus. Only counts are recorded.
"""
import argparse, bisect, collections, hashlib, json, re, sqlite3
from pathlib import Path

SECRET = re.compile(r'(?im)((?:password|api[_ -]?key|access[_ -]?token|secret[_ -]?key|密码|验证码|取件码|门锁码)\s*[:：=]?\s*)([^\s，,。；;]{3,})')
MENTION = re.compile(r'(?<![\w.])@([^@\u2005\n]{1,40}?)(?:\u2005|$)')


def mask(text):
    return SECRET.sub(lambda m: m[1] + '[REDACTED]', text)


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def varint(b, i):
    shift = result = 0
    while True:
        byte = b[i]; i += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, i
        shift += 7


def pb_fields(b):
    i, out = 0, []
    while i < len(b):
        key, i = varint(b, i)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, i = varint(b, i)
        elif wire == 2:
            n, i = varint(b, i); value = b[i:i + n]; i += n
        elif wire == 5:
            value = b[i:i + 4]; i += 4
        elif wire == 1:
            value = b[i:i + 8]; i += 8
        else:
            raise ValueError(f'wire type {wire}')
        out.append((field, value))
    return out


def load_contacts(path):
    contacts, members, group_names = {}, collections.defaultdict(set), collections.defaultdict(dict)
    if not path.exists():
        return contacts, members, group_names
    db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    contacts = {r['username']: dict(r) for r in db.execute('select id,username,local_type,alias,remark,nick_name,description from contact')}
    by_id = {c['id']: u for u, c in contacts.items()}
    for room, member in db.execute('select room_id,member_id from chatroom_member'):
        if room in by_id and member in by_id:
            members[by_id[room]].add(by_id[member])
    for room, buf in db.execute('select username, ext_buffer from chat_room'):
        try:
            for field, value in pb_fields(buf or b''):
                if field == 1 and isinstance(value, bytes):
                    m = dict(pb_fields(value))
                    if isinstance(m.get(1), bytes) and isinstance(m.get(2), bytes) and m[2]:
                        group_names[m[1].decode()][room] = m[2].decode('utf-8', 'replace').strip()
        except (ValueError, IndexError):
            continue
    return contacts, members, group_names


def kind_of(cid):
    return 'group' if cid.endswith('@chatroom') else 'public' if cid.startswith('gh_') else 'direct'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--export', required=True, type=Path)
    ap.add_argument('--owner', required=True, help="owner's own WeChat username (wxid or custom ID)")
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--since'); ap.add_argument('--until', help='inclusive; a date or "YYYY-MM-DD HH:MM:SS" local time')
    ap.add_argument('--holdout-percent', type=float, default=0)
    ap.add_argument('--holdout-salt', default='holdout-v1')
    ap.add_argument('--exclude-ids', type=Path, help='file with one export message ID per line to withhold')
    a = ap.parse_args()
    root = a.export.resolve()
    contacts, members, group_names = load_contacts(root / 'decrypted/contact/contact.db')
    excluded = set(a.exclude_ids.read_text().split()) if a.exclude_ids else set()

    rows, by_server, refers = [], {}, {}
    for conv in json.loads((root / 'index.json').read_text()):
        cid = conv.get('username') or conv['conversationTable']
        if kind_of(cid) == 'public':
            continue
        path = (root / conv['directory'] / 'chat.json').resolve()
        if not path.is_relative_to(root) or not path.exists():
            continue
        for n, m in enumerate(json.loads(path.read_text())['messages']):
            stamp = (m.get('time') or '')[:19].replace('T', ' ')
            day = stamp[:10]
            if (a.since and stamp[:len(a.since)] < a.since) or (a.until and stamp[:len(a.until)] > a.until):
                continue
            prov = m['provenance']
            mid = 'e_' + hashlib.sha256(f"{prov['database']}|{prov['table']}|{prov['rowid']}".encode()).hexdigest()[:14]
            typ, detail = m['type_name'], m.get('detail') or {}
            authored = m.get('content', '') if typ == '文本' else detail.get('text', '') if typ == '引用回复' else ''
            text = mask(authored) if isinstance(authored, str) and authored.strip() else ''
            if not text:
                content = (m.get('content') or '').strip() or f'[{typ}]'
                text = content if len(content) <= 600 else content[:600] + '…'
            held = mid in excluded or (a.holdout_percent and int(digest([cid, day, a.holdout_salt])[:8], 16) % 100 < a.holdout_percent)
            row = {'id': mid, 'conversation_id': cid, 'author_id': m.get('sender_username'), 'ordinal': n,
                   'timestamp': m.get('timestamp'), 'time': (m.get('time') or '')[:19].replace('T', ' '), 'type': typ,
                   'text': text, 'held': bool(held), 'names': m.get('sender_display_names') or []}
            if m.get('server_id'):
                by_server[(cid, str(m['server_id']))] = mid
            refer = detail.get('refer') if typ == '引用回复' and isinstance(detail.get('refer'), dict) else None
            if refer:
                refers[mid] = refer
            rows.append(row)

    unique = {}
    for r in rows:
        unique.setdefault(r['id'], r)
    rows = list(unique.values())
    held_times = collections.defaultdict(list)
    for r in rows:
        if r['held'] and r['timestamp'] is not None:
            held_times[r['conversation_id']].append(r['timestamp'])
    for v in held_times.values():
        v.sort()
    for r in rows:
        v = held_times.get(r['conversation_id'], [])
        if not r['held'] and r['timestamp'] is not None and v:
            i = bisect.bisect_left(v, r['timestamp'] - 1800)
            r['guard'] = i < len(v) and v[i] <= r['timestamp'] + 1800
    keep = [r for r in rows if not r['held'] and not r.get('guard')]
    keep.sort(key=lambda r: (r['conversation_id'], r['timestamp'] or 0, r['ordinal']))
    kept = {r['id'] for r in keep}

    def label(user):
        c = contacts.get(user) or {}
        return c.get('remark') or c.get('nick_name') or user

    seen_names = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in keep:
        if r['author_id']:
            for name in r['names']:
                seen_names[r['author_id']][r['conversation_id']].add(name)
    conv_names = {}
    for conv in {r['conversation_id'] for r in keep if kind_of(r['conversation_id']) == 'group'}:
        names = {}
        users = members.get(conv, set()) | {r['author_id'] for r in keep if r['conversation_id'] == conv and r['author_id']}
        for user in users:
            c = contacts.get(user) or {}
            for name in (*sorted(seen_names.get(user, {}).get(conv, ())), c.get('nick_name'), c.get('remark'), group_names.get(user, {}).get(conv)):
                if name:
                    names[name.strip()] = user
        conv_names[conv] = names

    a.out.mkdir(parents=True, exist_ok=True)
    stats, accounts = {}, set()
    with open(a.out / 'messages.jsonl', 'w', encoding='utf-8') as fh:
        for r in keep:
            msg = {k: r[k] for k in ('id', 'conversation_id', 'author_id', 'time', 'type', 'text')}
            refer = refers.get(r['id'])
            if refer:
                parent = by_server.get((r['conversation_id'], str(refer.get('svrid'))))
                msg['reply'] = {'ids': [parent] if parent in kept else [], 'sender': refer.get('sender'),
                                'summary': (refer.get('summary') or '')[:200]}
            if kind_of(r['conversation_id']) == 'group' and '@' in r['text']:
                found = []
                for match in MENTION.finditer(r['text']):
                    term = match.group(1).strip()
                    names = conv_names.get(r['conversation_id'], {})
                    hit = names.get(term) or names.get(max((n for n in names if term.startswith(n)), key=len, default=''))
                    found.append({'term': term, 'account': hit})
                if found:
                    msg['mentions'] = found
            fh.write(json.dumps(msg, ensure_ascii=False) + '\n')
            if r['author_id']:
                accounts.add(r['author_id'])
            s = stats.setdefault(r['conversation_id'], {'kind': kind_of(r['conversation_id']), 'messages': 0, 'owner_messages': 0,
                                                        'first': msg['time'], 'last': msg['time']})
            s['messages'] += 1
            s['owner_messages'] += r['author_id'] == a.owner
            s['last'] = msg['time']

    conversations = []
    for conv, s in sorted(stats.items(), key=lambda x: -x[1]['messages']):
        member_list = sorted(members.get(conv, set())) if s['kind'] == 'group' else sorted({conv, a.owner})
        accounts.update(member_list)
        conversations.append({'id': conv, 'title': label(conv), **s, 'members': member_list})
    account_rows = {}
    for user in sorted(accounts):
        c = contacts.get(user) or {}
        gn = {g: n for g, n in group_names.get(user, {}).items() if g in stats}
        for g, names in seen_names.get(user, {}).items():
            if g in stats and kind_of(g) == 'group' and g not in gn:
                other = sorted(n for n in names if n not in (c.get('nick_name'), c.get('remark')))
                if other:
                    gn[g] = other[0]
        account_rows[user] = {k: v for k, v in {'remark': c.get('remark'), 'nick': c.get('nick_name') or next(iter(sorted({n for v in seen_names.get(user, {}).values() for n in v})), None),
                                                'alias': c.get('alias'), 'description': c.get('description'), 'group_names': gn}.items() if v}
    directory = {'owner': a.owner, 'source': 'wechat-local-export', 'partition': 'build' if a.holdout_percent or excluded else 'all',
                 'conversations': conversations, 'accounts': account_rows}
    (a.out / 'directory.json').write_text(json.dumps(directory, ensure_ascii=False, indent=1))
    manifest = {'adapter': 'wechat_export', 'export': str(root), 'owner': a.owner, 'since': a.since, 'until': a.until,
                'holdout': {'percent': a.holdout_percent, 'salt': a.holdout_salt if a.holdout_percent else None,
                            'excluded_ids': len(excluded), 'withheld': sum(r['held'] for r in rows), 'guard_band': sum(bool(r.get('guard')) for r in rows)},
                'messages': len(keep), 'conversations': len(conversations), 'accounts': len(account_rows),
                'owner_messages': sum(s['owner_messages'] for s in stats.values()),
                'index_sha256': hashlib.sha256((root / 'index.json').read_bytes()).hexdigest()}
    (a.out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(json.dumps({k: manifest[k] for k in ('messages', 'conversations', 'accounts', 'owner_messages')} | {'withheld': manifest['holdout']['withheld']}, ensure_ascii=False))


if __name__ == '__main__':
    main()

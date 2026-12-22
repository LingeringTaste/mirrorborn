"""Read a normalized chat corpus the way a person scrolls a chat app. Deterministic; no inference.

Corpus directory (built by a source-specific adapter):
  messages.jsonl  one message per line: id, conversation_id, author_id, time, type, text,
                  optional reply {ids, sender, summary} and mentions [{term, account}]
  directory.json  {owner, conversations: [{id, title, kind, messages, owner_messages, first, last, members}],
                   accounts: {account: {remark, nick, alias, description, group_names: {conversation: name}}}}
  roster.json     optional working roster {people: [{person_id, name, aliases, accounts, relation_to_owner, ...}]}

Commands:
  convs  [--kind direct|group] [--min-owner N] [--match TEXT]
  read   CONV [--start N] [--count M] [--from DATE] [--to DATE] [--hide-media]
  around MESSAGE_ID [--before N] [--after N]
  grep   REGEX [--conv CONV] [--author ACCOUNT] [--context N] [--limit N]
  who    QUERY            account, person_id, name, alias, remark or group nickname
Lines are `message_id|time|speaker[Pid]|[回复 speaker: summary <id>] text`; speaker names use the
group nickname in that conversation, then remark, then nickname. @mentions are annotated with the
resolved speaker label and person id.
"""
import argparse, json, os, re, sys
from collections import defaultdict
from pathlib import Path


MEDIA = {'图片', '表情', '语音', '拍一拍', '视频'}


class Corpus:
    def __init__(self, path):
        path = Path(path)
        self.directory = json.loads((path / 'directory.json').read_text())
        self.owner = self.directory['owner']
        self.accounts = self.directory['accounts']
        self.convs = {c['id']: c for c in self.directory['conversations']}
        roster_path = path / 'roster.json'
        self.people = json.loads(roster_path.read_text())['people'] if roster_path.exists() else []
        self.person_of = {a: p for p in self.people for a in p.get('accounts', [])}
        self.messages, self.by_conv, self.index = [], defaultdict(list), {}
        with open(path / 'messages.jsonl', encoding='utf-8') as fh:
            for line in fh:
                m = json.loads(line)
                self.index[m['id']] = (m['conversation_id'], len(self.by_conv[m['conversation_id']]))
                self.by_conv[m['conversation_id']].append(m)
                self.messages.append(m)

    def name(self, account, conv=None):
        if not account:
            return '系统'
        if account == self.owner:
            return '我'
        a = self.accounts.get(account, {})
        return (conv and a.get('group_names', {}).get(conv)) or a.get('remark') or a.get('nick') or account

    def tag(self, account):
        p = self.person_of.get(account)
        return f"[{p['person_id']}]" if p and account != self.owner else ''

    def line(self, m, show_conv=False):
        conv = m['conversation_id']
        where = f"[{self.title(conv)}|{conv}] " if show_conv else ''
        text = m['text'].replace('\n', ' / ')
        for mention in m.get('mentions', []):
            if mention.get('account'):
                text = text.replace('@' + mention['term'], f"@{mention['term']}{{{self.name(mention['account'])}{self.tag(mention['account'])}}}", 1)
        reply = ''
        if 'reply' in m:
            r = m['reply']
            ids = ','.join(r.get('ids') or []) or '原消息不在材料内'
            reply = f"[回复 {r.get('sender') or '?'}: {(r.get('summary') or '')[:80]} <{ids}>] "
        return f"{m['id']}|{m['time'][:16]}|{where}{self.name(m['author_id'], conv)}{self.tag(m['author_id'])}|{reply}{text}"

    def title(self, conv):
        c = self.convs.get(conv, {})
        return c.get('title') or conv


def cmd_convs(c, a):
    rows = [x for x in c.directory['conversations'] if (not a.kind or x['kind'] == a.kind) and x['owner_messages'] >= a.min_owner
            and (not a.match or a.match in x['title'] or a.match in x['id'])]
    print(f'# {len(rows)} conversations: id|kind|title|messages|owner_messages|first..last|members')
    for x in rows:
        print(f"{x['id']}|{x['kind']}|{x['title']}{c.tag(x['id']) if x['kind'] == 'direct' else ''}|{x['messages']}|{x['owner_messages']}|{x['first'][:10]}..{x['last'][:10]}|{len(x['members'])}")


def cmd_read(c, a):
    rows = c.by_conv.get(a.conv)
    if rows is None:
        sys.exit(f'unknown conversation {a.conv}; try `convs --match`')
    rows = [m for m in rows if (not a.since or m['time'] >= a.since) and (not a.until or m['time'][:len(a.until)] <= a.until)]
    page = rows[a.start:a.start + a.count]
    shown = [m for m in page if not (a.hide_media and m['type'] in MEDIA)]
    print(f"# {c.title(a.conv)} ({a.conv}) {len(rows)} messages; showing {a.start}..{min(len(rows), a.start + a.count)}"
          + (f"; {len(page) - len(shown)} image/sticker/voice/pat lines hidden" if a.hide_media else ''))
    for m in shown:
        print(c.line(m))


def cmd_around(c, a):
    if a.message_id not in c.index:
        sys.exit(f'unknown message {a.message_id}')
    conv, i = c.index[a.message_id]
    rows = c.by_conv[conv]
    print(f"# {c.title(conv)} ({conv}) messages {max(0, i - a.before)}..{min(len(rows), i + a.after + 1)} of {len(rows)}")
    for m in rows[max(0, i - a.before):i + a.after + 1]:
        print(('>> ' if m['id'] == a.message_id else '') + c.line(m))


def cmd_grep(c, a):
    pattern = re.compile(a.regex)
    pool = c.by_conv.get(a.conv, []) if a.conv else c.messages
    hits = [m for m in pool if pattern.search(m['text']) and (not a.author or m['author_id'] == a.author)]
    print(f'# {len(hits)} matches; showing {min(len(hits), a.limit)}')
    for m in hits[:a.limit]:
        if a.context:
            conv, i = c.index[m['id']]
            print('--')
            for x in c.by_conv[conv][max(0, i - a.context):i + a.context + 1]:
                print(('>> ' if x['id'] == m['id'] else '   ') + c.line(x, show_conv=x['id'] == m['id']))
        else:
            print(c.line(m, show_conv=not a.conv))


def cmd_who(c, a):
    q = a.query
    found = {}
    for p in c.people:
        if q in (p['person_id'], p.get('name')) or any(q == x.get('value') or q in (x.get('value') or '') for x in p.get('aliases', [])) \
                or q in p.get('accounts', []):
            for acc in p.get('accounts', []) or ['']:
                found.setdefault(acc, p)
    for acc, info in c.accounts.items():
        if q == acc or any(q in (v or '') for v in (info.get('remark'), info.get('nick'), info.get('alias'))) \
                or any(q in n for n in info.get('group_names', {}).values()):
            found.setdefault(acc, c.person_of.get(acc))
    if not found:
        print('no match')
    for acc, p in list(found.items())[:a.limit]:
        print('==', acc or '(no account)')
        if p:
            print('  person:', json.dumps({k: v for k, v in p.items() if k != 'accounts'}, ensure_ascii=False))
        if acc in c.accounts:
            info = c.accounts[acc]
            print('  account:', json.dumps({k: v for k, v in info.items() if k != 'group_names'}, ensure_ascii=False))
            for g, n in info.get('group_names', {}).items():
                print(f'  in group {c.title(g)} ({g}) as {n}')
            directs = [x['id'] for x in c.directory['conversations'] if x['kind'] == 'direct' and x['id'] == acc]
            groups = [x['id'] for x in c.directory['conversations'] if x['kind'] == 'group' and acc in x['members']]
            spoke = defaultdict(int)
            for m in c.messages:
                if m['author_id'] == acc:
                    spoke[m['conversation_id']] += 1
            print(f'  direct: {directs or "none"}; member of {len(groups)} groups; messages by conversation: '
                  + ', '.join(f'{c.title(k)}={v}' for k, v in sorted(spoke.items(), key=lambda x: -x[1])[:12]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--corpus', default=os.environ.get('CHAT_CORPUS'), help='corpus directory (or $CHAT_CORPUS)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('convs'); p.add_argument('--kind'); p.add_argument('--min-owner', type=int, default=0); p.add_argument('--match')
    p = sub.add_parser('read'); p.add_argument('conv'); p.add_argument('--start', type=int, default=0); p.add_argument('--count', type=int, default=300)
    p.add_argument('--from', dest='since'); p.add_argument('--to', dest='until'); p.add_argument('--hide-media', action='store_true')
    p = sub.add_parser('around'); p.add_argument('message_id'); p.add_argument('--before', type=int, default=15); p.add_argument('--after', type=int, default=15)
    p = sub.add_parser('grep'); p.add_argument('regex'); p.add_argument('--conv'); p.add_argument('--author')
    p.add_argument('--context', type=int, default=0); p.add_argument('--limit', type=int, default=80)
    p = sub.add_parser('who'); p.add_argument('query'); p.add_argument('--limit', type=int, default=12)
    a = ap.parse_args()
    if not a.corpus:
        sys.exit('pass --corpus or set CHAT_CORPUS')
    globals()['cmd_' + a.cmd](Corpus(a.corpus), a)


if __name__ == '__main__':
    main()

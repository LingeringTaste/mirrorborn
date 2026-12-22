"""Agent-session adapter: AI coding-assistant histories -> chat_reader corpus.

  agent_sessions.py --export DIR [DIR ...] --owner ACCOUNT --out CORPUS_DIR [--user-cap 2400] [--assistant-cap 500]

Input: one or more output folders of the `conversation-history-export` skill (each has `conversations.jsonl`,
one session per line: tool, session_id, started_at, cwd, title, purpose, history_completeness, messages
[{role, text, timestamp}]). Several exports are merged by (tool, session_id); when both have a session the one
with more messages wins, so an older export keeps transcripts that were later pruned from the machine.

Model: each tool (codex, claude_code, copilot_cli, vscode_copilot, ...) is one direct conversation between the
owner and that assistant. Sessions are concatenated in time order; each starts with a system line (author null)
carrying title, tool, working directory, purpose and completeness. Long messages keep head and tail with an
explicit omission marker (pasted logs and code are mostly in the middle). Obvious secrets are masked.

Outputs messages.jsonl / directory.json / manifest.json, plus sessions.json: which session each message came
from and which messages were trimmed. That provenance stays out of messages.jsonl so scan agents only see the
reader fields.
"""
import argparse
import collections
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ = timezone(timedelta(hours=8))
SECRET = re.compile(r'(?im)((?:password|passwd|pwd|api[_ -]?key|access[_ -]?token|secret[_ -]?key|client[_ -]?secret|accountkey|sharedaccesskey|密码|验证码)\s*[:：=]\s*["\']?)([^\s"\'，,。；;]{3,})')
TOKENS = re.compile(r'\b(sk-[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abp]-[A-Za-z0-9\-]{10,}|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}|AKIA[0-9A-Z]{16})')
BEARER = re.compile(r'(?i)(bearer\s+)([A-Za-z0-9._\-]{20,})')
URLCRED = re.compile(r'([a-z][a-z0-9+.\-]*://[^\s:/@]+:)([^\s@/]{3,})(@)', re.I)
PII = re.compile(r'(?<![0-9A-Za-z])(\d{17}[\dXx]|1[3-9]\d{9})(?![0-9A-Za-z])')
CTXKEY = re.compile(r'(?i)((?:key|token|secret|password|credential|auth)[^\n]{0,30}?)([A-Za-z0-9_\-+/=.]{24,})')
SIG = re.compile(r'(?i)([?&]sig=)([^&\s"]{10,})')
TOOLS = {'codex': 'Codex', 'claude_code': 'Claude Code', 'copilot_cli': 'Copilot CLI', 'vscode_copilot': 'VS Code Copilot'}


def mask(text):
    text = SECRET.sub(lambda m: m[1] + '[REDACTED]', text)
    text = TOKENS.sub('[REDACTED]', text)
    text = BEARER.sub(lambda m: m[1] + '[REDACTED]', text)
    text = CTXKEY.sub(lambda m: m[1] + ('[REDACTED]' if sum(c.isdigit() for c in m[2]) >= 4 and sum(c.isalpha() for c in m[2]) >= 8 and '/' not in m[2] else m[2]), text)
    text = PII.sub('[REDACTED]', text)
    text = URLCRED.sub(lambda m: m[1] + '[REDACTED]' + m[3], text)
    return SIG.sub(lambda m: m[1] + '[REDACTED]', text)


def trim(text, cap, head, tail):
    if len(text) <= cap:
        return text, 0
    cut = len(text) - head - tail
    return f'{text[:head]}\n[……中间省略 {cut} 字（多为粘贴的日志/代码/长回复）……]\n{text[-tail:]}', cut


def when(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(TZ)
    except ValueError:
        return None


def load_sessions(exports):
    """Merge exports by (tool, session_id); the copy with more messages wins."""
    merged, picked = {}, collections.Counter()
    for i, folder in enumerate(exports):
        for line in (folder / 'conversations.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            s = json.loads(line)
            key = (s['tool'], s['session_id'])
            if key not in merged or len(s.get('messages') or []) >= len(merged[key][1].get('messages') or []):
                merged[key] = (i, s)
    for i, _ in merged.values():
        picked[str(exports[i])] += 1
    return [s for _, s in merged.values()], dict(picked)


def build(exports, owner, out, user_cap=2400, assistant_cap=500):
    sessions, picked = load_sessions(exports)
    per_tool = collections.defaultdict(list)
    for s in sessions:
        per_tool[s['tool']].append(s)
    out.mkdir(parents=True, exist_ok=True)
    stats, trimmed, provenance = {}, collections.Counter(), {}
    with open(out / 'messages.jsonl', 'w', encoding='utf-8') as fh:
        for tool, items in sorted(per_tool.items()):
            conv = agent = f'agent:{tool}'
            items.sort(key=lambda s: (when(s.get('started_at')) or datetime.max.replace(tzinfo=TZ), s['session_id']))
            st = stats.setdefault(conv, {'kind': 'direct', 'messages': 0, 'owner_messages': 0, 'first': None, 'last': None, 'sessions': 0})
            for s in items:
                start = when(s.get('started_at')) or next((when(m.get('timestamp')) for m in s['messages'] if when(m.get('timestamp'))), None)
                last = start
                purpose = s.get('purpose') or {}
                header = (f"【会话开始】{s.get('title') or ''} | 工具 {TOOLS.get(tool, tool)} | 目录 {s.get('cwd') or '未知'} | "
                          f"用途 {purpose.get('label') or ''} | 记录 {s.get('history_completeness')}")
                rows = [(None, start, header, True)]
                for m in s['messages']:
                    t = when(m.get('timestamp')) or last
                    last = t or last
                    who = owner if m['role'] == 'user' else agent
                    text = mask(m.get('text') or '')
                    if m['role'] == 'user':
                        text, cut = trim(text, user_cap, user_cap * 11 // 24, user_cap * 11 // 24)
                    else:
                        text, cut = trim(text, assistant_cap, assistant_cap * 2 // 3, assistant_cap // 4)
                    trimmed[m['role']] += cut
                    rows.append((who, t, text, cut == 0))
                st['sessions'] += 1
                for n, (who, t, text, complete) in enumerate(rows):
                    mid = 'm_' + hashlib.sha256(f"{tool}|{s['session_id']}|{n}".encode()).hexdigest()[:16]
                    ts = t.strftime('%Y-%m-%d %H:%M:%S') if t else '0000-00-00 00:00:00'
                    fh.write(json.dumps({'id': mid, 'conversation_id': conv, 'author_id': who, 'time': ts,
                                         'type': 'system' if who is None else 'text', 'text': text}, ensure_ascii=False) + '\n')
                    provenance[mid] = {'tool': tool, 'session_id': s['session_id'], **({} if complete else {'text_complete': False})}
                    st['messages'] += 1
                    st['owner_messages'] += who == owner
                    if t:
                        st['first'] = min(st['first'] or ts, ts)
                        st['last'] = max(st['last'] or ts, ts)
    conversations = [{'id': c, 'title': TOOLS.get(c.split(':', 1)[1], c.split(':', 1)[1]), **s, 'members': sorted({c, owner})}
                     for c, s in sorted(stats.items(), key=lambda x: -x[1]['messages'])]
    accounts = {owner: {'nick': owner, 'description': '导出记录的主人（本人）'}}
    for c in stats:
        accounts[c] = {'remark': TOOLS.get(c.split(':', 1)[1], c.split(':', 1)[1]), 'description': 'AI 编程助手（工具，不是真人）'}
    (out / 'directory.json').write_text(json.dumps({'owner': owner, 'source': 'conversation-history-export', 'partition': 'all',
                                                    'conversations': conversations, 'accounts': accounts}, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'sessions.json').write_text(json.dumps(provenance, ensure_ascii=False), encoding='utf-8')
    manifest = {'adapter': 'agent_sessions', 'exports': [str(e) for e in exports], 'sessions_from_export': picked, 'owner': owner,
                'since': None, 'until': None, 'holdout': {'percent': 0, 'withheld': 0}, 'sessions': len(sessions),
                'messages': sum(s['messages'] for s in stats.values()), 'conversations': len(conversations), 'accounts': len(accounts),
                'owner_messages': sum(s['owner_messages'] for s in stats.values()),
                'trim': {'user_cap': user_cap, 'assistant_cap': assistant_cap, 'chars_omitted': dict(trimmed)},
                'source_sha256': [hashlib.sha256((e / 'conversations.jsonl').read_bytes()).hexdigest() for e in exports],
                'adapter_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
    return manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--export', type=Path, nargs='+', required=True)
    ap.add_argument('--owner', required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--user-cap', type=int, default=2400)
    ap.add_argument('--assistant-cap', type=int, default=500)
    a = ap.parse_args()
    m = build(a.export, a.owner, a.out, a.user_cap, a.assistant_cap)
    print(json.dumps({k: m[k] for k in ('sessions', 'sessions_from_export', 'messages', 'conversations', 'owner_messages', 'trim')}, ensure_ascii=False))


if __name__ == '__main__':
    main()

"""Verify an agent scan file against a reading corpus: schema, references, verbatim quotes and coverage.

  verify_scan.py --corpus DIR SCAN.json [--roster roster.json]
Exits 1 when problems remain. Semantic correctness is not checked.
"""
import argparse, json, re, sys
from pathlib import Path

DIMS = {'身份背景', '工作与职业', '项目与活动', '经历与事件', '习惯与做事方式', '兴趣与话题偏好', '偏好与习惯',
        '目标与计划', '阶段状态', '健康', '关系经历', '地点与出行', '消费与财务', '其他'}  # 偏好与习惯: scan-only legacy bucket
REL_TYPES = {'伴侣', '配偶', '家人', '朋友', '同学', '同事', '上下级', '合作对象', '服务提供者', '相识', '其他'}
FACT_KEYS = ('subject', 'dimension', 'predicate', 'value', 'time_kind', 'start', 'end', 'basis', 'modality', 'evidence', 'note')
norm = lambda s: re.sub(r'\s+', '', s or '')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--corpus', required=True)
    ap.add_argument('--roster')
    ap.add_argument('scan')
    a = ap.parse_args()
    corpus = Path(a.corpus)
    directory = json.loads((corpus / 'directory.json').read_text())
    owner = directory['owner']
    messages, per_conv = {}, {}
    for line in open(corpus / 'messages.jsonl', encoding='utf-8'):
        m = json.loads(line)
        messages[m['id']] = m
        per_conv[m['conversation_id']] = per_conv.get(m['conversation_id'], 0) + 1
    roster_path = Path(a.roster) if a.roster else corpus / 'roster.json'
    roster = {p['person_id'] for p in json.loads(roster_path.read_text())['people']} if roster_path.exists() else set()
    scan = json.loads(Path(a.scan).read_text())
    keys = {p.get('key') for p in scan.get('people', [])}
    problems = []

    def ref_ok(ref, allow_me=True):
        return (allow_me and ref == 'me') or ref in roster or (isinstance(ref, str) and ref.startswith('new:') and ref[4:] in keys)

    def check_evidence(tag, evidence, owner_only=False, required=True):
        if required and not evidence:
            problems.append(f'{tag}: no evidence')
        for e in evidence or []:
            m = messages.get(e.get('message_id'))
            if not m:
                problems.append(f'{tag}: unknown message {e.get("message_id")}')
            elif not e.get('quote') or norm(e['quote']) not in norm(m['text']):
                problems.append(f'{tag}: quote not verbatim in {e["message_id"]}: {e.get("quote")}')
            elif owner_only and m['author_id'] != owner:
                problems.append(f'{tag}: behavior evidence not authored by owner {e["message_id"]}')

    def check_ids(tag, ids):
        for i in ids or []:
            if i not in messages:
                problems.append(f'{tag}: unknown message {i}')

    for c in scan.get('conversations', []):
        if c not in per_conv:
            problems.append(f'conversation not in corpus: {c}')
    for c in scan.get('coverage', []):
        total = per_conv.get(c.get('conversation_id'))
        if total is None:
            problems.append(f'coverage: unknown conversation {c.get("conversation_id")}')
            continue
        covered = set()
        for start, end in c.get('ranges', []):
            covered.update(range(max(0, start), min(total, end)))
        if c.get('read') == 'full' and len(covered) < total:
            problems.append(f'coverage {c["conversation_id"]}: marked full but ranges cover {len(covered)}/{total}')
    missing = set(scan.get('conversations', [])) - {c.get('conversation_id') for c in scan.get('coverage', [])}
    for c in sorted(missing):
        problems.append(f'coverage: no entry for {c}')
    for i, p in enumerate(scan.get('people', [])):
        tag = f'people[{i}] {p.get("key")}'
        if not p.get('key') or not p.get('label'):
            problems.append(f'{tag}: key and label required')
        if p.get('resolved_to') and p['resolved_to'] not in roster:
            problems.append(f'{tag}: resolved_to not in roster')
        check_ids(tag, p.get('message_ids'))
        for acc in p.get('accounts', []):
            if acc not in directory['accounts']:
                problems.append(f'{tag}: unknown account {acc}')
        for al in p.get('aliases', []):
            check_ids(f'{tag} alias {al.get("value")}', al.get('message_ids'))
    for i, m in enumerate(scan.get('mentions', [])):
        tag = f'mentions[{i}] {m.get("term")}'
        check_ids(tag, [m.get('message_id')])
        if m.get('resolved_to') and not ref_ok(m['resolved_to']):
            problems.append(f'{tag}: bad resolved_to {m["resolved_to"]}')
    for i, r in enumerate(scan.get('relations', [])):
        tag = f'relations[{i}] {r.get("from")}->{r.get("to")}'
        if not ref_ok(r.get('from')) or not ref_ok(r.get('to')):
            problems.append(f'{tag}: bad reference')
        if r.get('type') not in REL_TYPES:
            problems.append(f'{tag}: bad type {r.get("type")}')
        check_evidence(tag, r.get('evidence'))
    for i, d in enumerate(scan.get('dyads', [])):
        tag = f'dyads[{i}] {d.get("person")}'
        if not ref_ok(d.get('person'), allow_me=False):
            problems.append(f'{tag}: bad person')
        check_evidence(tag, d.get('evidence'))
    for i, f in enumerate(scan.get('facts', [])):
        tag = f'facts[{i}] {f.get("predicate")}'
        problems += [f'{tag}: missing {k}' for k in FACT_KEYS if k not in f]
        if not ref_ok(f.get('subject')):
            problems.append(f'{tag}: bad subject {f.get("subject")}')
        if f.get('dimension') not in DIMS:
            problems.append(f'{tag}: bad dimension {f.get("dimension")}')
        check_evidence(tag, f.get('evidence'))
    for i, b in enumerate(scan.get('behavior', [])):
        tag = f'behavior[{i}]'
        if b.get('person') and not ref_ok(b['person'], allow_me=False):
            problems.append(f'{tag}: bad person {b["person"]}')
        check_evidence(tag, b.get('evidence'), owner_only=True)
    for i, r in enumerate(scan.get('roster_issues', [])):
        check_ids(f'roster_issues[{i}]', r.get('message_ids') if isinstance(r, dict) else [])
    counts = {k: len(scan.get(k, [])) for k in ('people', 'mentions', 'relations', 'dyads', 'facts', 'behavior', 'roster_issues')}
    print(json.dumps({**counts, 'problems': len(problems)}, ensure_ascii=False))
    print('\n'.join(problems[:80]))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()

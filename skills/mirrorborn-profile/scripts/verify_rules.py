"""Verify behavior rules attached to the network against their input and the reading corpus.

  verify_rules.py --corpus DIR --input R.input.json OUTPUT.json
Checks: every input behavior item is cited by a rule or dropped with a reason; every subclaim maps to query/response examples with exact quotes and speaking-subject authorship;
applicability uses the relation vocabulary; generalization status matches the people observed; exclusive rules name a dyad.
New extraction requires principle/claims/examples; --legacy is explicit archived flat-rule compatibility.
Exits 1 when problems remain. Semantic correctness is not checked.
"""
import argparse, json, re, sys
from rule_schema import validate_hierarchy
from pathlib import Path

REL_TYPES = {'伴侣', '配偶', '家人', '朋友', '同学', '同事', '上下级', '合作对象', '服务提供者', '相识', '其他', '任意'}
CLOSENESS = {'很亲近', '亲近', '熟悉', '一般', '生疏', '事务', '任意'}
SETTINGS = {'私聊', '群聊', '任意'}
GEN = {'multi_person', 'single_person_provisional', 'exclusive'}
norm = lambda s: re.sub(r'\s+', '', s or '')

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--corpus', required=True)
ap.add_argument('--input', required=True)
ap.add_argument('--legacy', action='store_true', help='Validate archived flat rules explicitly; not for new extraction')
ap.add_argument('output')
a = ap.parse_args()
corpus = Path(a.corpus)
owner_acct = json.loads((corpus / 'directory.json').read_text())['owner']
messages = {}
for line in open(corpus / 'messages.jsonl', encoding='utf-8'):
    m = json.loads(line)
    messages[m['id']] = m
inp = json.loads(Path(a.input).read_text())
out = json.loads(Path(a.output).read_text())
subject_acct = inp.get('subject_account') or owner_acct
people = {p['id'] for p in inp.get('people', [])}
if isinstance(inp.get('owner'), str) and inp['owner']:
    people.add(inp['owner'])

person_accounts = {p['id']:set(p.get('accounts') or []) for p in inp.get('people', []) if p.get('accounts')}
roster = corpus / 'roster.json'
if roster.exists():
    for p in json.loads(roster.read_text()).get('people', []):
        pid=p.get('person_id') or p.get('id')
        if pid in people and p.get('accounts'):person_accounts.setdefault(pid,set()).update(p['accounts'])
items = {b['item'] for b in inp['behavior']}
problems, used, ids = [], set(), set()

def quotes(tag, evidence, owner_only):
    for e in evidence or []:
        m = messages.get(e.get('message_id'))
        if not m:
            problems.append(f'{tag}: unknown message {e.get("message_id")}')
        elif not e.get('quote') or (norm(e['quote']) not in norm(m['text']) if a.legacy else e['quote'] not in m['text']):
            problems.append(f'{tag}: quote not verbatim in {e.get("message_id")}: {e.get("quote")}')
        elif owner_only and m['author_id'] != subject_acct:
            problems.append(f'{tag}: example not authored by speaking subject {e["message_id"]}')
        if e.get('person') and e['person'] not in people:
            problems.append(f'{tag}: unknown person {e["person"]}')

for r in out.get('rules', []):
    tag = r.get('id', '?')
    if tag in ids:
        problems.append(f'duplicate rule id {tag}')
    ids.add(tag)
    ap_ = r.get('applies_to') or {}
    for t in ap_.get('relation_types', []):
        if t not in REL_TYPES:
            problems.append(f'{tag}: relation type {t}')
    for c in ap_.get('closeness', []):
        if c not in CLOSENESS:
            problems.append(f'{tag}: closeness {c}')
    if ap_.get('setting') not in SETTINGS:
        problems.append(f'{tag}: setting {ap_.get("setting")}')
    if not ap_.get('relation_types') or not ap_.get('situation'):
        problems.append(f'{tag}: applies_to needs relation_types and situation')
    if a.legacy and not r.get('claims'):
        if not r.get('operation'):
            problems.append(f'{tag}: operation missing')
    else:
        problems.extend(validate_hierarchy(r, messages, subject_acct, people, person_accounts))
    if r.get('generalization') not in GEN:
        problems.append(f'{tag}: generalization {r.get("generalization")}')
    obs = set(r.get('observed_with', []))
    for p in obs:
        if p not in people:
            problems.append(f'{tag}: unknown observed person {p}')
    if r.get('generalization') == 'multi_person' and len(obs) < 2 and not r.get('group_observed'):
        problems.append(f'{tag}: multi_person needs at least two observed people or group_observed')
    if r.get('generalization') == 'exclusive' and r.get('dyad') not in people:
        problems.append(f'{tag}: exclusive rule needs dyad person')
    if len(r.get('examples', [])) < 1:
        problems.append(f'{tag}: no examples')
    if a.legacy and not r.get('claims'):
        quotes(tag, r.get('examples'), True)
    quotes(tag + ' counter', r.get('counterexamples'), True)
    for i in r.get('from_items', []):
        if i not in items:
            problems.append(f'{tag}: unknown item {i}')
        used.add(i)
for x in out.get('dropped', []):
    if not x.get('reason'):
        problems.append(f'dropped {x.get("item")}: no reason')
    if x.get('item') not in items:
        problems.append(f'dropped unknown item {x.get("item")}')
    used.add(x.get('item'))
for i in sorted(items - used):
    problems.append(f'input item not accounted for: {i}')
print(json.dumps({'rules': len(out.get('rules', [])), 'items': len(items), 'unused': len(items - used), 'problems': len(problems)}, ensure_ascii=False))
for p in problems[:80]:
    print(' -', p)
sys.exit(1 if problems else 0)

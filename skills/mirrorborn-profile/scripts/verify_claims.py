"""Verify a consolidation output against its input partition and the reading corpus.

  verify_claims.py --corpus DIR --input P.input.json OUTPUT.json
Checks: every input item is used by a claim/dyad/card or dropped with a reason; subjects and objects are known people;
one attribute per fact (no ；-joined bundles); evidence quotes are verbatim; required fields and vocabularies.
Exits 1 when problems remain. Semantic correctness is not checked.
"""
import argparse, json, re, sys
from pathlib import Path

# 偏好与习惯 is split: topic-agnostic 习惯与做事方式 (resident) vs topic-tagged 兴趣与话题偏好 (retrieved by topic).
DIMS = {'身份背景', '工作与职业', '项目与活动', '经历与事件', '习惯与做事方式', '兴趣与话题偏好', '目标与计划', '阶段状态', '健康',
        '关系经历', '地点与出行', '消费与财务', '其他'}
REL_TYPES = {'伴侣', '配偶', '家人', '朋友', '同学', '同事', '上下级', '合作对象', '服务提供者', '相识', '其他'}
TIME_KINDS = {'时点', '时段', '截至当时', '长期或习惯', '不明'}
STATUS = {'default_accepted', 'needs_owner', 'owner_fixed'}
ROLES = {'supports', 'challenges', 'context'}
norm = lambda s: re.sub(r'\s+', '', s or '')

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--corpus', required=True)
ap.add_argument('--input', required=True)
ap.add_argument('output')
ap.add_argument('--existing', help='base knowledge.json of an incremental run: validates existing_updates and id collisions')
a = ap.parse_args()
messages = {}
for line in open(Path(a.corpus) / 'messages.jsonl', encoding='utf-8'):
    m = json.loads(line)
    messages[m['id']] = m
directory_path = Path(a.corpus) / 'directory.json'
owner_account = json.loads(directory_path.read_text()).get('owner') if directory_path.exists() else None
owner_active_conversations = {m.get('conversation_id') for m in messages.values()
    if owner_account and m.get('author_id') == owner_account and m.get('conversation_id')}
inp = json.loads(Path(a.input).read_text())
out = json.loads(Path(a.output).read_text())
people = {p['id'] for p in inp['people']} | {inp['owner']}
known = {p['id'] for p in inp.get('known_people', [])}  # valid mention targets outside the partition


def own_names(person):
    names = {person.get('name') or '', person.get('display_name') or ''}
    names |= {(a.get('value', '') if isinstance(a, dict) else str(a)) for a in person.get('aliases', [])}
    return {n.strip() for n in names if len(n.strip()) >= 2} - GENERIC_ADDRESS


# Labels and generic forms of address are not names; repeating them in a value is fine.
GENERIC_ADDRESS = {'本人', '我', '兄弟', '哥哥', '姐姐', '弟弟', '妹妹', '老婆', '老公', '宝宝', '宝贝', '老板', '同学', '老师',
                   '妈妈', '爸爸', '阿姨', '叔叔', '对象', '女朋友', '男朋友', '朋友', '同事', '领导', '哥', '姐', '大哥', '小王'}


names_of = {p['id']: own_names(p) for p in inp['people']}
out_claims = {c.get('id'): c for c in out.get('claims', [])}
item_rows = [x for k in ('facts', 'relations', 'dyads', 'people_items') for x in inp.get(k, [])]
items = {x['item'] for x in item_rows}
about_items = {x['item']: x for x in inp.get('people_items', [])}
problems, used, ids = [], set(), set()
if len(items) != len(item_rows):
    problems.append('duplicate input items')
for row in about_items.values():
    if row.get('subject') not in people or not row.get('about', '').strip():
        problems.append(f"{row['item']}: invalid person/about item")
    if not row.get('message_ids') or any(mid not in messages for mid in row['message_ids']):
        problems.append(f"{row['item']}: missing or unknown build source IDs")
    if row.get('evidence'):
        problems.append(f"{row['item']}: about text is not source quotation evidence")

def ev(tag, evidence, required=True):
    if required and not evidence:
        problems.append(f'{tag}: no evidence')
    for e in evidence or []:
        m = messages.get(e.get('message_id'))
        if not m:
            problems.append(f'{tag}: unknown message {e.get("message_id")}')
        elif not e.get('quote') or norm(e['quote']) not in norm(m['text']):
            problems.append(f'{tag}: quote not verbatim in {e.get("message_id")}: {e.get("quote")}')
        if e.get('role', 'supports') not in ROLES:
            problems.append(f'{tag}: bad evidence role {e.get("role")}')

def take(tag, refs, subjects):
    if not refs:
        problems.append(f'{tag}: from_items empty')
    for r in refs or []:
        if r not in items:
            problems.append(f'{tag}: unknown item {r}')
        if r in about_items and about_items[r].get('subject') not in subjects:
            problems.append(f'{tag}: unrelated person/about item {r}')
        used.add(r)

def about_fact_scope(tag, row):
    if not any(ref in about_items for ref in row.get('from_items', [])):
        return
    if not any(e.get('role', 'supports') == 'supports'
        and messages.get(e.get('message_id'), {}).get('conversation_id') in owner_active_conversations
        for e in row.get('evidence', [])):
        problems.append(f'{tag}: about-derived fact/dyad requires owner-active source support')

for c in out.get('claims', []):
    tag = c.get('id', '?')
    if tag in ids:
        problems.append(f'duplicate claim id {tag}')
    ids.add(tag)
    if c.get('subject') not in people:
        problems.append(f'{tag}: unknown subject {c.get("subject")}')
    if c.get('kind') == 'relation':
        if c.get('object') not in people:
            problems.append(f'{tag}: unknown object {c.get("object")}')
        if c.get('predicate') not in REL_TYPES:
            problems.append(f'{tag}: relation type {c.get("predicate")}')
    elif c.get('kind') == 'fact':
        about_fact_scope(tag, c)
        if c.get('dimension') == '偏好与习惯':
            problems.append(f'{tag}: 偏好与习惯 is split — use 习惯与做事方式 (any topic) or 兴趣与话题偏好 (with topics)')
        elif c.get('dimension') not in DIMS:
            problems.append(f'{tag}: dimension {c.get("dimension")}')
        if c.get('dimension') == '兴趣与话题偏好':
            topics = c.get('topics')
            if not isinstance(topics, list) or not topics or not all(isinstance(t, str) and t.strip() for t in topics):
                problems.append(f'{tag}: 兴趣与话题偏好 needs nonempty topics')
        if c.get('dimension') == '关系经历':
            # A relationship experience is an edge: it is about the subject with a specific person.
            if c.get('object') not in people or c.get('object') == c.get('subject'):
                problems.append(f'{tag}: 关系经历 needs object (the other person)')
        elif c.get('object') and c.get('object') not in people:
            problems.append(f'{tag}: unknown object {c.get("object")}')
        if not c.get('predicate') or not c.get('value'):
            problems.append(f'{tag}: predicate/value missing')
        if '；' in c.get('value', '') or ';' in c.get('value', ''):
            problems.append(f'{tag}: value looks bundled (；) — split into separate claims')
    else:
        problems.append(f'{tag}: kind must be fact or relation')
    repeated = sorted(n for n in names_of.get(c.get('subject'), ()) if n in c.get('value', ''))
    if repeated:
        problems.append(f'{tag}: value repeats the subject\'s own name ({repeated[0]}) — state only the attribute/relationship')
    if c.get('superseded_by') is not None:
        newer = out_claims.get(c['superseded_by'])
        if not newer or newer is c or newer.get('subject') != c.get('subject'):
            problems.append(f'{tag}: superseded_by must name another claim about the same subject in this output')
        if not (c.get('time') or {}).get('end'):
            problems.append(f'{tag}: a superseded claim needs time.end')
    mentions = c.get('mentions', [])
    if not isinstance(mentions, list) or any(m not in people and m not in known for m in mentions):
        problems.append(f'{tag}: mentions must list known people ids')
    t = c.get('time') or {}
    if t.get('kind') not in TIME_KINDS:
        problems.append(f'{tag}: time.kind {t.get("kind")}')
    if c.get('status') not in STATUS:
        problems.append(f'{tag}: status {c.get("status")}')
    if c.get('status') == 'needs_owner' and not c.get('question'):
        problems.append(f'{tag}: needs_owner without question')
    ev(tag, c.get('evidence'))
    take(tag, c.get('from_items'), {c.get('subject'), c.get('object')})
for d in out.get('dyads', []):
    tag = f'dyad {d.get("person")}'
    if d.get('person') not in people:
        problems.append(f'{tag}: unknown person')
    ev(tag, d.get('evidence'))
    take(tag, d.get('from_items'), {d.get('person'), inp['owner']})
    about_fact_scope(tag, d)
for card in out.get('people', []):
    if card.get('id') not in people:
        problems.append(f'card {card.get("id")}: unknown person')
for x in out.get('dropped', []):
    if not x.get('reason'):
        problems.append(f'dropped {x.get("item")}: no reason')
    if x.get('item') not in items:
        problems.append(f'dropped {x.get("item")}: unknown item')
    used.add(x.get('item'))
if a.existing or out.get('existing_updates'):
    # Incremental run: a delta claim may add evidence to or supersede an existing (base) claim.
    base = {c['id']: c for c in json.loads(Path(a.existing).read_text(encoding='utf-8'))['claims']} if a.existing else {}
    if not a.existing:
        problems.append('existing_updates need --existing <base knowledge.json>')
    for c in out.get('claims', []):
        if c.get('id') in base:
            problems.append(f'{c["id"]}: id already used by an existing claim — give delta claims new ids')
    for u in out.get('existing_updates', []):
        tag = f'existing_update {u.get("claim")}'
        old, new = base.get(u.get('claim')), out_claims.get(u.get('by_claim'))
        if u.get('action') not in ('evidence', 'supersede'):
            problems.append(f'{tag}: action must be evidence or supersede')
        if not old:
            problems.append(f'{tag}: no such existing claim')
        if not new:
            problems.append(f'{tag}: by_claim {u.get("by_claim")} is not a claim in this output')
        if old and new and old.get('subject') != new.get('subject'):
            problems.append(f'{tag}: existing and new claim are about different subjects')
        if old and u.get('action') == 'supersede':
            if old.get('status') == 'owner_fixed':
                problems.append(f'{tag}: owner-fixed claims are never superseded; add evidence or leave both')
            if not re.match(r'^\d{4}(-\d{2}){0,2}$', str(u.get('end') or '')):
                problems.append(f'{tag}: supersede needs end (date the new value started)')
for r in sorted(items - used):
    problems.append(f'input item not accounted for: {r}')
print(json.dumps({'claims': len(out.get('claims', [])), 'dyads': len(out.get('dyads', [])), 'cards': len(out.get('people', [])),
                  'dropped': len(out.get('dropped', [])), 'items': len(items), 'unused': len(items - used), 'problems': len(problems)}, ensure_ascii=False))
for p in problems[:80]:
    print(' -', p)
sys.exit(1 if problems else 0)

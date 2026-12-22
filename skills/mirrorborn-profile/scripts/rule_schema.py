"""Deterministic hierarchy/evidence checks for extracted conversation rules."""
from copy import deepcopy

PERSON_FIELDS = {'person', 'person_id', 'subject', 'subject_person', 'subject_person_id', 'dyad'}
PERSON_LIST_FIELDS = {'observed_with', 'person_ids', 'participants'}


def remap_rule_people(rule, fix):
    """Remap known person-reference fields; never rewrite prose, evidence or account IDs."""
    def walk(value, key=None):
        if isinstance(value, dict):
            return {k: walk(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [fix(x) if key in PERSON_LIST_FIELDS and isinstance(x, str) else walk(x) for x in value]
        if key in PERSON_FIELDS and isinstance(value, str):
            return fix(value)
        return deepcopy(value)
    return walk(rule)


def rule_people(rule):
    found = set()
    def walk(value, key=None):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for item in value:
                if key in PERSON_LIST_FIELDS and isinstance(item, str):
                    found.add(item)
                else:
                    walk(item)
        elif key in PERSON_FIELDS and isinstance(value, str):
            found.add(value)
    walk(rule)
    return found


def validate_hierarchy(rule, messages, subject_account, people, person_accounts=None):
    """Return structural/provenance errors; semantic support still requires source reading."""
    tag = rule.get('id', '?')
    person_accounts = person_accounts or {}
    errors = []
    def error(text):
        errors.append(f'{tag}: {text}')
    def text(value):
        return isinstance(value, str) and bool(value.strip())
    if not text(rule.get('title')):
        error('title missing')
    if not text(rule.get('principle')):
        error('principle missing; flat operation is not a hierarchical rule')
    claims = rule.get('claims')
    examples = rule.get('examples')
    if not isinstance(claims, list) or not claims:
        error('claims must be a nonempty list')
        claims = []
    if not isinstance(examples, list) or not examples:
        error('examples must be a nonempty list')
        examples = []
    example_ids, used, claim_ids = set(), set(), set()
    positions = {}
    for i, (mid, message) in enumerate(messages.items()):
        positions[mid] = i
    for example in examples:
        if not isinstance(example, dict):
            error('example must be an object')
            continue
        eid = example.get('id')
        if not text(eid) or eid in example_ids:
            error(f'invalid or duplicate example id {eid}')
        else:
            example_ids.add(eid)
        if not text(example.get('context')):
            error(f'{eid}: context missing')
        if type(example.get('response_is_excerpt')) is not bool:
            error(f'{eid}: response_is_excerpt must be boolean')
        if example.get('mode') == 'dialogue':
            dialogue = example.get('dialogue')
            focus = example.get('focus_message_ids')
            if not isinstance(dialogue, list) or not dialogue:
                error(f'{eid}: dialogue must be a nonempty evidence list')
                dialogue = []
            if not isinstance(focus, list) or not focus or any(not text(mid) for mid in focus) or len(set(focus)) != len(focus):
                error(f'{eid}: focus_message_ids must be nonempty unique message IDs')
                focus = []
            if example.get('query') or example.get('response'):
                error(f'{eid}: dialogue mode cannot mix query/response evidence')
            located = []
            for snippet in dialogue:
                if not isinstance(snippet, dict):
                    error(f'{eid}: dialogue evidence must be object')
                    continue
                mid = snippet.get('message_id');message = messages.get(mid)
                if message is None:
                    error(f'{eid}: unknown message {mid}')
                    continue
                if not text(snippet.get('quote')) or snippet['quote'] not in (message.get('text') or ''):
                    error(f'{eid}: quote not verbatim in {mid}')
                if message.get('content_origin') in ('quoted_or_forwarded','simulated') or message.get('type') in ('聊天记录','文章','转发'):
                    error(f'{eid}: dialogue evidence is not authored source material in {mid}')
                pid = snippet.get('person')
                if pid and pid not in people:
                    error(f'{eid}: unknown evidence person {pid}')
                if pid and pid in person_accounts and message.get('author_id') not in person_accounts[pid]:
                    error(f'{eid}: dialogue person/author mismatch in {mid}')
                if mid in focus and message.get('author_id') != subject_account:
                    error(f'{eid}: focus not authored by speaking subject in {mid}')
                if mid in focus and rule.get('subject_person_id') and pid and pid != rule['subject_person_id']:
                    error(f'{eid}: focus person differs from speaking subject in {mid}')
                located.append(mid)
            if len(set(located)) != len(located):
                error(f'{eid}: duplicate source message')
            if not set(focus).issubset(located):
                error(f'{eid}: focus_message_ids must be in dialogue')
            if located and len({messages[mid].get('conversation_id') for mid in located}) != 1:
                error(f'{eid}: dialogue spans different conversations')
            if [positions[mid] for mid in located] != sorted(positions[mid] for mid in located):
                error(f'{eid}: dialogue source order is reversed')
            if located and example.get('response_is_excerpt') is False:
                conv=messages[located[0]].get('conversation_id');lo,hi=positions[located[0]],positions[located[-1]]
                omitted=[mid for mid,m in messages.items() if lo<=positions[mid]<=hi and m.get('conversation_id')==conv and mid not in located]
                if omitted:error(f'{eid}: omitted dialogue messages require response_is_excerpt=true')
            continue
        if example.get('mode') not in (None, 'query_response'):
            error(f'{eid}: unknown example mode {example.get("mode")}')
        located = {'query': [], 'response': []}
        for side in located:
            snippets = example.get(side)
            if not isinstance(snippets, list) or not snippets:
                error(f'{eid}: {side} must be a nonempty evidence list')
                continue
            for snippet in snippets:
                if not isinstance(snippet, dict):
                    error(f'{eid}: {side} evidence must be object')
                    continue
                mid = snippet.get('message_id')
                message = messages.get(mid)
                if message is None:
                    error(f'{eid}: unknown message {mid}')
                    continue
                quote = snippet.get('quote')
                if not text(quote) or quote not in (message.get('text') or ''):
                    error(f'{eid}: quote not verbatim in {mid}')
                is_subject = message.get('author_id') == subject_account
                if side == 'response' and not is_subject:
                    error(f'{eid}: response not authored by speaking subject in {mid}')
                if side == 'query' and is_subject:
                    error(f'{eid}: query authored by speaking subject in {mid}')
                if snippet.get('person') and snippet['person'] not in people:
                    error(f'{eid}: unknown evidence person {snippet["person"]}')
                located[side].append(mid)
        q, a = located['query'], located['response']
        ids = q + a
        if len(set(ids)) != len(ids):
            error(f'{eid}: duplicate source message')
        if ids and len({messages[mid].get('conversation_id') for mid in ids}) != 1:
            error(f'{eid}: query and response span different conversations')
        for side in located:
            order = [positions[mid] for mid in located[side]]
            if order != sorted(order):
                error(f'{eid}: {side} source order is reversed')
        if q and a and max(positions[mid] for mid in q) >= min(positions[mid] for mid in a):
            error(f'{eid}: query must precede response')
        if a and example.get('response_is_excerpt') is False:
            conv = messages[a[0]].get('conversation_id')
            lo, hi = min(positions[mid] for mid in a), max(positions[mid] for mid in a)
            omitted = [mid for mid, m in messages.items() if lo <= positions[mid] <= hi and m.get('conversation_id') == conv and m.get('author_id') == subject_account and mid not in a]
            if omitted:
                error(f'{eid}: omitted subject messages require response_is_excerpt=true')
    for claim in claims:
        if not isinstance(claim, dict):
            error('claim must be an object')
            continue
        cid = claim.get('id')
        if not text(cid) or cid in claim_ids:
            error(f'invalid or duplicate claim id {cid}')
        else:
            claim_ids.add(cid)
        if not text(claim.get('text')):
            error(f'{cid}: claim text missing')
        refs = claim.get('example_ids')
        if not isinstance(refs, list) or not refs:
            error(f'{cid}: every subclaim needs example_ids')
            continue
        if len(set(refs)) != len(refs):
            error(f'{cid}: duplicate example reference')
        for ref in refs:
            if ref not in example_ids:
                error(f'{cid}: unknown example {ref}')
            used.add(ref)
        for observation in claim.get('relationship_manifestations', []):
            if not isinstance(observation, dict) or not text(observation.get('text')):
                error(f'{cid}: manifestation needs explanatory text')
                continue
            targets = observation.get('illustrates_claim_ids')
            all_claim_ids = {c.get('id') for c in claims if isinstance(c, dict)}
            if not isinstance(targets, list) or not targets or not set(targets).issubset(all_claim_ids):
                error(f'{cid}: invalid manifestation target claims')
            evidence_refs = observation.get('example_ids')
            if not isinstance(evidence_refs, list) or not evidence_refs:
                error(f'{cid}: manifestation needs linked example_ids')
                continue
            for ref in evidence_refs + observation.get('contrast_with', []):
                if ref not in example_ids:
                    error(f'{cid}: unknown manifestation example {ref}')
                used.add(ref)
        contrasts = claim.get('contrast_with', [])
        if not isinstance(contrasts, list) or any(ref not in example_ids for ref in contrasts):
            error(f'{cid}: invalid contrast_with example')
    for eid in sorted(example_ids - used):
        error(f'{eid}: example not attached to any subclaim')
    return errors

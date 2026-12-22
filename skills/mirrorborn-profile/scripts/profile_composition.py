"""Compose evidence-backed common principles with applicable relationship refinements.

This selects declared scopes; it does not infer a person's traits or judge situations.
Common rules remain conditional repertoires, never a sequence of required actions.
"""
from copy import deepcopy


def _setting_matches(rule, setting):
    declared = (rule.get('applies_to') or {}).get('setting')
    return not declared or declared == '任意' or declared == setting


def _relationship_matches(rule, recipient_id, relation_types, closeness, setting):
    if not _setting_matches(rule, setting):
        return False
    dyad = rule.get('dyad')
    if dyad:
        return dyad == recipient_id
    if rule.get('generalization') == 'exclusive':
        return False
    applicability = rule.get('applies_to') or {}
    types = set(applicability.get('relation_types') or [])
    observed = recipient_id in (rule.get('observed_with') or [])
    type_match = '任意' in types or bool(types.intersection(relation_types))
    if not observed and not type_match:
        return False
    levels = set(applicability.get('closeness') or [])
    if levels and '任意' not in levels:
        if closeness is None:
            # Exact observed scope is supported without guessing its closeness.
            return observed
        if closeness not in levels:
            return False
    return True


def _prune_examples(rule):
    """Keep the examples mapped to the selected claims, including contrasts."""
    if not rule.get('claims'):
        return rule
    refs = set()
    for claim in rule['claims']:
        refs.update(claim.get('example_ids') or [])
        refs.update(claim.get('contrast_with') or [])
        for manifestation in claim.get('relationship_manifestations') or []:
            refs.update(manifestation.get('example_ids') or [])
            refs.update(manifestation.get('contrast_with') or [])
    examples = {}
    for example in rule.get('examples') or []:
        eid = example['id']
        if eid in examples and examples[eid] != example:
            raise ValueError(f'conflicting example definition: {eid}')
        examples[eid] = example
    missing = refs.difference(examples)
    if missing:
        raise ValueError(f'missing linked examples: {sorted(missing)}')
    rule['examples'] = [example for eid, example in examples.items() if eid in refs]
    return rule


def compose_rule_packages(rules, recipient_id, relation_types=(), closeness=None,
                          setting='私聊', owner_id=None):
    """Return deep-copied selected packages in source order.

    ``profile_layer='common'`` marks a deliberately synthesized cross-relationship
    principle. These are always available (within their declared setting), with
    conditional applicability expressed by the principle and examples. A common
    marker must not be assigned merely because ``generalization='multi_person'``.

    Other rules are scoped relationships, including legacy flat rules. A selected
    relationship with ``relationship_kind='manifestation'`` contributes examples
    and explanation attached to its ``illustrates_claim_ids`` in the common family,
    never new behavioral obligations. A ``variation`` joins or explicitly replaces
    claims using ``replaces_claim_ids``; a ``unique`` trait remains scoped standalone.
    Missing relationship_kind retains historical refinement behavior.
    ``replaces_claim_ids`` explicitly replaces narrower duplicate claims;
    replacement conflicts and dangling references fail rather than silently stack.
    Self-chat selects common packages only. No source input is mutated.
    """
    source = deepcopy(list(rules))
    by_id = {}
    for rule in source:
        rid = rule.get('id')
        if not rid or rid in by_id:
            raise ValueError(f'missing or duplicate rule id: {rid}')
        by_id[rid] = rule
        layer = rule.get('profile_layer')
        if layer not in (None, 'common', 'relationship'):
            raise ValueError(f'unknown profile_layer: {layer}')
        if layer == 'common' and (rule.get('dyad') or rule.get('generalization') == 'exclusive'):
            raise ValueError(f'common rule has exclusive dyad: {rid}')
    for rule in source:
        parent_id = rule.get('refines_rule_id')
        kind = rule.get('relationship_kind')
        if kind not in (None, 'manifestation', 'variation', 'unique'):
            raise ValueError(f'unknown relationship_kind: {kind}')
        if kind and rule.get('profile_layer') == 'common':
            raise ValueError(f'common rule has relationship_kind: {rule["id"]}')
        if kind in ('manifestation', 'variation') and not parent_id:
            raise ValueError(f'{kind} requires a common parent: {rule["id"]}')
        if kind == 'unique' and parent_id:
            raise ValueError(f'unique rule cannot refine a parent: {rule["id"]}')
        replaced = rule.get('replaces_claim_ids') or []
        if not isinstance(replaced, list) or len(set(replaced)) != len(replaced):
            raise ValueError(f'invalid replacement claims: {rule["id"]}')
        if replaced and not parent_id:
            raise ValueError(f'replacement without parent: {rule["id"]}')
        if parent_id:
            parent = by_id.get(parent_id)
            if not parent or parent.get('profile_layer') != 'common':
                raise ValueError(f'dangling/non-common parent: {parent_id}')
            parent_claims = {claim['id'] for claim in parent.get('claims') or []}
            if not set(replaced).issubset(parent_claims):
                raise ValueError(f'unknown parent replacement claims: {rule["id"]}')
            if rule.get('profile_layer') == 'common' or not rule.get('claims'):
                raise ValueError(f'refinement must be hierarchical relationship: {rule["id"]}')
            if kind == 'manifestation':
                if replaced:
                    raise ValueError(f'manifestation cannot replace claims: {rule["id"]}')
                for claim in rule['claims']:
                    illustrated = claim.get('illustrates_claim_ids')
                    if (not isinstance(illustrated, list) or not illustrated
                            or any(not isinstance(cid, str) for cid in illustrated)
                            or len(set(illustrated)) != len(illustrated)
                            or not set(illustrated).issubset(parent_claims)):
                        raise ValueError(f'invalid manifestation illustration claims: {rule["id"]}/{claim.get("id")}')
                    if not claim.get('example_ids'):
                        raise ValueError(f'manifestation needs linked examples: {rule["id"]}/{claim.get("id")}')

    selected = []
    self_chat = owner_id is not None and recipient_id == owner_id
    for rule in source:
        if rule.get('profile_layer') == 'common':
            if _setting_matches(rule, setting):
                selected.append(rule)
        elif not self_chat and _relationship_matches(rule, recipient_id, set(relation_types), closeness, setting):
            selected.append(rule)

    families = {r['id']: r for r in selected if r.get('profile_layer') == 'common'}
    replacements = {}
    for rule in selected:
        parent_id = rule.get('refines_rule_id')
        if not parent_id or rule.get('relationship_kind') == 'manifestation':
            continue
        parent = families.get(parent_id)
        if parent is None:
            raise ValueError(f'selected refinement without selected parent: {rule["id"]}')
        for cid in rule.get('replaces_claim_ids') or []:
            if (parent_id, cid) in replacements:
                raise ValueError(f'conflicting replacements for {parent_id}/{cid}')
            replacements[parent_id, cid] = rule['id']
        if 'composed_from' not in parent:
            parent['composed_from'] = [parent_id]
        parent['composed_from'].append(rule['id'])
        parent.setdefault('relationship_principles', []).append({'rule_id': rule['id'], 'principle': rule['principle']})
        original = parent.get('claims') or []
        replaced = set(rule.get('replaces_claim_ids') or [])
        first = next((i for i, claim in enumerate(original) if claim['id'] in replaced), len(original))
        insertion = sum(claim['id'] not in replaced for claim in original[:first])
        remaining = [claim for claim in original if claim['id'] not in replaced]
        existing = {claim['id'] for claim in remaining}
        if any(claim['id'] in existing for claim in rule['claims']):
            raise ValueError(f'duplicate composed claim id: {rule["id"]}')
        # Refining the short-confirmation branch must not move it after technical exposition.
        parent['claims'] = remaining[:insertion] + rule['claims'] + remaining[insertion:]
        parent.setdefault('examples', []).extend(rule.get('examples') or [])
        for field in ('from_items', 'observed_with'):
            parent[field] = list(dict.fromkeys((parent.get(field) or []) + (rule.get(field) or [])))

    # Manifestations explain a shared clause in this relationship; they never add
    # another behavioral clause or an additional relationship principle to follow.
    for rule in selected:
        if rule.get('relationship_kind') != 'manifestation':
            continue
        parent = families.get(rule['refines_rule_id'])
        if parent is None:
            raise ValueError(f'selected manifestation without selected parent: {rule["id"]}')
        claims = {claim['id']: claim for claim in parent.get('claims') or []}
        for observation in rule['claims']:
            entry = {'text': observation['text'],
                     'example_ids': deepcopy(observation['example_ids']),
                     'source_rule_id': rule['id'], 'source_claim_id': observation['id'],
                     'illustrates_claim_ids': deepcopy(observation['illustrates_claim_ids'])}
            if observation.get('contrast_with'):
                entry['contrast_with'] = deepcopy(observation['contrast_with'])
            for cid in observation['illustrates_claim_ids']:
                if cid not in claims:
                    # Do not silently attach an old-clause example to a different
                    # replacement branch whose meaning may contradict it.
                    raise ValueError(f'manifestation target replaced by selected variation: {rule["id"]}/{cid}')
            # One display anchor avoids repeating the same observation/examples
            # under every supported clause. Full links remain explicit metadata.
            anchor = observation['illustrates_claim_ids'][0]
            claims[anchor].setdefault('relationship_manifestations', []).append(entry)
        parent.setdefault('composed_from', [parent['id']]).append(rule['id'])
        parent.setdefault('examples', []).extend(rule.get('examples') or [])
        for field in ('from_items', 'observed_with'):
            parent[field] = list(dict.fromkeys((parent.get(field) or []) + (rule.get(field) or [])))

    return [_prune_examples(rule) for rule in selected if not rule.get('refines_rule_id')]

"""Derive a scoped profile (e.g. work only) from a compiled knowledge.json without changing the full graph.

  apply_scope.py --knowledge merge/knowledge.json --scope scope.json --out merge/knowledge-<scope>.json

scope.json is the owner's (or main agent's) explicit decision, kept with the run:
  {"note": "why / what this scope is", "drop_people": [person ids], "drop_claims": [claim ids]}
Dropped: the listed people and every claim about them or with them as object, the listed claims, members of a
dropped roll-up, and roll-ups whose members are all dropped. Mentions of dropped people are removed from the
remaining claims, and their dyads and identity flags go too. A superseded_by pointing at a dropped claim is
cleared. Nothing outside the listed scope changes; the full knowledge.json stays the source of truth, so rerun
this after every recompile. The result records the scope under `scope`.
"""
import argparse
import json
from pathlib import Path


def apply_scope(k, scope):
    people = set(scope.get('drop_people') or []) - {k['owner']}
    claims = set(scope.get('drop_claims') or [])
    for c in k['claims']:
        if c['subject'] in people or c.get('object') in people:
            claims.add(c['id'])
    changed = True
    while changed:
        changed = False
        for c in k['claims']:
            if c['id'] in claims:
                continue
            members = c.get('rolled_from') or []
            if (members and all(m in claims for m in members)) or c.get('rolled_into') in claims:
                claims.add(c['id'])
                changed = True
    before = len(k['claims'])
    k['claims'] = [c for c in k['claims'] if c['id'] not in claims]
    for c in k['claims']:
        if c.get('mentions'):
            c['mentions'] = [m for m in c['mentions'] if m not in people]
        if c.get('superseded_by') in claims:
            c.pop('superseded_by')
    k['people'] = [p for p in k['people'] if p['id'] not in people]
    for p in k['people']:
        if 'facts_claim_ids' in p:
            p['facts_claim_ids'] = [i for i in p['facts_claim_ids'] if i not in claims]
    if isinstance(k.get('dyads'), list):
        k['dyads'] = [d for d in k['dyads'] if d.get('person') not in people]
    elif isinstance(k.get('dyads'), dict):
        k['dyads'] = {pid: d for pid, d in k['dyads'].items() if pid not in people}
    k['identity_flags'] = [f for f in k.get('identity_flags') or [] if not set(f.get('people') or []) & people]
    k['scope'] = {'note': scope.get('note', ''), 'dropped_people': sorted(people), 'dropped_claims': len(claims)}
    return {'people': len(k['people']), 'claims_before': before, 'claims': len(k['claims']), 'dropped_claims': before - len(k['claims'])}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--knowledge', type=Path, required=True)
    ap.add_argument('--scope', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    k = json.loads(a.knowledge.read_text(encoding='utf-8'))
    stats = apply_scope(k, json.loads(a.scope.read_text(encoding='utf-8')))
    a.out.write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == '__main__':
    main()

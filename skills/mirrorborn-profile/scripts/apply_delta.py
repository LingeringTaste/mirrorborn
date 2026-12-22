"""Fold a consolidated delta into a new run (incremental run, step 8).

  apply_delta.py --base <base run> --delta-claims <dir of D*.json> --delta-resolved <delta resolved.json>
      --version V --out <new run>

Writes <new run>/merge/:
  claims/            the base claim files unchanged + the delta claim files, each delta claim stamped added_in=V
  resolved.json      base people with the delta's people folded in (accounts, aliases, scan refs and abouts unioned;
                     people new in the delta appended)
  delta-decisions.json  existing_updates turned into compiler decisions: `evidence` -> claim_merges keeping the
                     existing id; `supersede` -> claim_overrides giving the existing claim time.end and superseded_by
  delta-report.json  what changed: new claims, evidence added, superseded, new people, touched subjects
Then compile with the base decision files followed by delta-decisions.json. Existing claim ids never change, so
roll-ups, owner answers and scopes that reference them keep working.
"""
import argparse
import json
import shutil
from pathlib import Path


def union(a, b):
    out = list(a or [])
    for x in b or []:
        if x not in out:
            out.append(x)
    return out


def fold_people(base, delta):
    people = {p['id']: dict(p) for p in base['people']}
    added = []
    for p in delta['people']:
        if p['id'] in people:
            old = people[p['id']]
            for key in ('accounts', 'aliases', 'scan_refs', 'abouts', 'roster_ids'):
                old[key] = union(old.get(key), p.get(key))
        else:
            people[p['id']] = dict(p)
            added.append(p['id'])
    return {**base, 'people': list(people.values())}, added


def apply_delta(base_run, delta_claims, delta_resolved, version, out_run):
    base_merge, out_merge = base_run / 'merge', out_run / 'merge'
    (out_merge / 'claims').mkdir(parents=True, exist_ok=True)
    base_claims = {}
    for f in sorted((base_merge / 'claims').glob('*.json')):
        shutil.copyfile(f, out_merge / 'claims' / f.name)
        base_claims.update({c['id']: c for c in json.loads(f.read_text(encoding='utf-8')).get('claims', [])})
    base_ids = set(base_claims)
    merges, overrides, report = [], [], {'version': version, 'new_claims': [], 'evidence_added': [], 'superseded': []}
    for f in sorted(Path(delta_claims).glob('*.json')):
        if (out_merge / 'claims' / f.name).exists():
            raise SystemExit(f'delta claim file {f.name} would overwrite a base file; name delta partitions with the version prefix')
        d = json.loads(f.read_text(encoding='utf-8'))
        for c in d.get('claims', []):
            if c['id'] in base_ids:
                raise SystemExit(f"delta claim id {c['id']} already exists in the base run")
            c['added_in'] = version
        evidence_only = set()
        for u in d.get('existing_updates', []):
            if u['action'] == 'evidence':
                merges.append({'keep': u['claim'], 'merge': [u['by_claim']], 'by': 'main_agent', 'note': f'{version}: new evidence for an existing claim'})
                report['evidence_added'].append({'claim': u['claim'], 'from': u['by_claim']})
                evidence_only.add(u['by_claim'])
            else:
                new = next(c for c in d['claims'] if c['id'] == u['by_claim'])
                old_time = (base_claims.get(u['claim']) or {}).get('time') or {}
                overrides.append({'claim': u['claim'], 'superseded_by': u['by_claim'], 'by': 'main_agent', 'note': f'{version}: replaced by a newer value',
                                  'time': {**old_time, 'end': u['end']}})
                report['superseded'].append({'claim': u['claim'], 'by': u['by_claim'], 'value': new.get('value'), 'end': u['end']})
        report['new_claims'] += [{'id': c['id'], 'subject': c['subject'], 'predicate': c.get('predicate'), 'value': c.get('value')}
                                 for c in d.get('claims', []) if c['id'] not in evidence_only]
        report.setdefault('touched_subjects', set()).update(c['subject'] for c in d.get('claims', []))
        (out_merge / 'claims' / f.name).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
    resolved, new_people = fold_people(json.loads((base_merge / 'resolved.json').read_text(encoding='utf-8')),
                                       json.loads(Path(delta_resolved).read_text(encoding='utf-8')))
    (out_merge / 'resolved.json').write_text(json.dumps(resolved, ensure_ascii=False, indent=1), encoding='utf-8')
    (out_merge / 'delta-decisions.json').write_text(json.dumps({'claim_merges': merges, 'claim_overrides': overrides}, ensure_ascii=False, indent=1), encoding='utf-8')
    names = {p['id']: p.get('name') for p in resolved['people']}
    report['new_people'] = [{'id': pid, 'name': names.get(pid)} for pid in new_people]
    report['touched_subjects'] = sorted(report.get('touched_subjects', set()))
    (out_merge / 'delta-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', type=Path, required=True)
    ap.add_argument('--delta-claims', type=Path, required=True)
    ap.add_argument('--delta-resolved', type=Path, required=True)
    ap.add_argument('--version', required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    r = apply_delta(a.base, a.delta_claims, a.delta_resolved, a.version, a.out)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()

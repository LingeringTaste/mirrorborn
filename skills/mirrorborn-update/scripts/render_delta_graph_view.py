"""Render a delta-highlighted profile graph HTML built directly on mirrorborn's render_graph_view.py.

Usage:
  python render_delta_graph_view.py --knowledge knowledge-work.json --corpus corpus --delta-report delta-report.json --out delta-report.html
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

DEFAULT_RENDER = Path(__file__).resolve().parents[2] / "mirrorborn-profile" / "scripts" / "render_graph_view.py"


def build_delta_payload(knowledge_path: Path, report_path: Path) -> dict:
    knowledge = json.loads(knowledge_path.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    new_people_ids = [
        p["id"] if isinstance(p, dict) else p
        for p in report.get("new_people", [])
    ]
    new_people_set = set(new_people_ids)
    new_claim_ids = set(report.get("new_claims", []))
    version = report.get("version", "DELTA")

    claims_by_id = {c["id"]: c for c in knowledge.get("claims", [])}
    node_changes: dict[str, dict] = {}

    def ensure_node(pid: str):
        if pid not in node_changes:
            node_changes[pid] = {
                "status": "new" if pid in new_people_set else "updated",
                "items": [],
            }
        return node_changes[pid]

    for pid in new_people_ids:
        ensure_node(pid)

    for cid in report.get("new_claims", []):
        c = claims_by_id.get(cid)
        if not c:
            continue
        quote = ""
        ev = c.get("evidence") or []
        if ev and isinstance(ev[0], dict):
            quote = ev[0].get("quote", "")[:140]
        pred = c.get("predicate") or c.get("topic") or c.get("kind", "fact")
        val = c.get("value", "")
        subj = c.get("subject")
        obj = c.get("object")
        if subj:
            ensure_node(subj)["items"].append({
                "id": cid,
                "type": "new_claim",
                "label": "New relation" if c.get("kind") == "relation" else "New fact",
                "pred": pred,
                "value": val,
                "quote": quote,
            })
        if obj and obj != subj:
            ensure_node(obj)["items"].append({
                "id": cid,
                "type": "mentioned",
                "label": "Linked update",
                "pred": pred,
                "value": val,
                "quote": quote,
            })

    return {
        "version": version,
        "new_people": new_people_ids,
        "new_claim_ids": sorted(new_claim_ids),
        "node_changes": node_changes,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--knowledge", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--delta-report", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--render-script", default=str(DEFAULT_RENDER))
    args = ap.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            sys.executable,
            args.render_script,
            "--knowledge",
            args.knowledge,
            "--corpus",
            args.corpus,
            "--out",
            str(out_path),
        ],
        check=True,
    )

    payload = build_delta_payload(Path(args.knowledge), Path(args.delta_report))
    html = out_path.read_text(encoding="utf-8")
    delta_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    if "/*DELTA_DATA*/null" not in html:
        raise SystemExit("Template missing /*DELTA_DATA*/null marker")
    html = html.replace("/*DELTA_DATA*/null", delta_json, 1)
    out_path.write_text(html, encoding="utf-8")
    print(json.dumps({
        "version": payload["version"],
        "new_people": len(payload["new_people"]),
        "changed_nodes": len(payload["node_changes"]),
        "new_claims": len(payload["new_claim_ids"]),
        "out": str(out_path),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

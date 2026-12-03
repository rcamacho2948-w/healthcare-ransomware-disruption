"""Write plain-text evidence packs (stored source text, no coding) for coders.

Packs contain third-party news text, so they are generated locally and git-ignored.
usage: python src/export_evidence_pack.py [--only-double-coded]
"""
import argparse

import pandas as pd

from common import ROOT, double_coded_ids, load_record

OUT = ROOT / "data" / "evidence_packs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only-double-coded", action="store_true")
    a = ap.parse_args()
    sel = pd.read_csv(ROOT / "data" / "selected_incidents.csv", dtype=str)
    ids = double_coded_ids(sel) if a.only_double_coded else list(sel.incident_id)
    OUT.mkdir(parents=True, exist_ok=True)
    for r in sel[sel.incident_id.isin(ids)].itertuples():
        rec = load_record(r.uuid)
        lines = [f"INCIDENT {r.incident_id}: {r.victim}  (dataset incident-date {r.incident_date})", ""]
        for i, s in enumerate(rec["sources"], 1):
            lines += [f"=== SOURCE {i}  published {s.get('date-published')}", s["url"], "", s.get("content", ""), ""]
        (OUT / f"{r.incident_id}.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(ids)} packs to {OUT}: {ids}")


if __name__ == "__main__":
    main()

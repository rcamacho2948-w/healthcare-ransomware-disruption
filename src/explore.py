"""Demo / inspection tool: show every coded claim of one incident with its verbatim
source quote, or list the whole sample.

  python src/explore.py              # table of the 24 incidents
  python src/explore.py H22-5        # claims + quotes for one incident
  python src/explore.py --gaps       # incidents/dimensions with nothing reported
"""
import sys
import textwrap

import pandas as pd

from common import RESULTS

cl = pd.read_csv(RESULTS / "claims_verified.csv", dtype=str, keep_default_na=False)
inc = pd.read_csv(RESULTS / "incident_table.csv", dtype=str, keep_default_na=False)

if len(sys.argv) == 1:
    print(inc[["incident_id", "victim", "country", "ransomware_basis", "n_sources"]].to_string(index=False))
elif sys.argv[1] == "--gaps":
    g = pd.read_csv(RESULTS / "tables" / "grid_status.csv", index_col=0)
    for i, row in g.iterrows():
        miss = [d for d, s in row.items() if s == "not_reported"]
        if miss:
            print(f"{i:6} not reported: {', '.join(miss)}")
else:
    r = inc[inc.incident_id == sys.argv[1]].iloc[0]
    print(f"{r.incident_id}  {r.victim}  [{r.country}]  basis={r.ransomware_basis}  sources={r.n_sources}\n")
    for d, g in cl[cl.incident_id == r.incident_id].groupby("dimension", sort=False):
        print(f"== {d}")
        for c in g.itertuples():
            tag = {"reported": "+", "reported_absent": "0", "not_reported": "?"}[c.status]
            print(f" [{tag}] {c.category}  ({c.evidence_type})")
            if c.supporting_text not in ("", "-"):
                print(textwrap.indent(textwrap.fill(f'"{c.supporting_text}"', 100), "      "))
                print(f"      {c.source_url}  [{c.source_date}]")
            if c.note:
                print(f"      note: {c.note}")

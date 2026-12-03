"""Stage 3: inter-coder agreement.

Compares coder A and coder B on the pre-specified double-coded incidents
(common.double_coded_ids). Two levels:

 1. dimension level  - for each (incident, dimension) the coded status:
       reported / reported_absent / not_reported   (reported wins over absent)
 2. category level   - Jaccard overlap of the (incident, dimension, category) sets of
       'reported' claims. Cohen's kappa is NOT used here: the universe of units is
       the union of both coders' labels, so one coder always marks every unit
       present and kappa degenerates to 0.

Writes results/agreement_summary.csv and results/disagreements.csv; the latter is
the starting point of data/coding/disagreement_log.csv, where the team records the
resolution of each disagreement and the guide revision it caused.

usage: python src/agreement.py data/coding/claims_coder_B.tsv
"""
import sys

import pandas as pd

from coding_io import DIMENSIONS, read_claims
from common import CODING, RESULTS, ROOT, double_coded_ids


def kappa(a, b):
    a, b = list(a), list(b)
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    labels = set(a) | set(b)
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po


def dim_status(df):
    out = {}
    for (inc, dim), g in df.groupby(["incident_id", "dimension"]):
        s = set(g.status)
        out[(inc, dim)] = "reported" if "reported" in s else ("reported_absent" if "reported_absent" in s else "not_reported")
    return out


def cats(df):
    r = df[df.status == "reported"]
    return set(zip(r.incident_id, r.dimension, r.category))


def main(path_b):
    sel = pd.read_csv(ROOT / "data" / "selected_incidents.csv", dtype=str)
    ids = double_coded_ids(sel)
    A = read_claims(CODING / "claims_coder_A.tsv")
    B = read_claims(path_b)
    A, B = A[A.incident_id.isin(ids)], B[B.incident_id.isin(ids)]
    missing = set(ids) - set(B.incident_id)
    if missing:
        sys.exit(f"coder B has not coded: {sorted(missing)}")

    sa, sb = dim_status(A), dim_status(B)
    units = [(i, d) for i in ids for d in DIMENSIONS]
    la = [sa.get(u, "not_reported") for u in units]
    lb = [sb.get(u, "not_reported") for u in units]
    k1, p1 = kappa(la, lb)

    ca, cb = cats(A), cats(B)
    universe = sorted(ca | cb)
    jac = len(ca & cb) / len(universe) if universe else 1.0

    pd.DataFrame([
        dict(level="dimension status", units=len(units), percent_agreement=round(p1, 3), cohen_kappa=round(k1, 3)),
        dict(level="category overlap (Jaccard)", units=len(universe), percent_agreement=round(jac, 3), cohen_kappa=""),
    ]).to_csv(RESULTS / "agreement_summary.csv", index=False)

    rows = []
    for u, x, y in zip(units, la, lb):
        if x != y:
            rows.append(dict(incident_id=u[0], level="dimension", dimension=u[1], category="",
                             coder_A=x, coder_B=y, resolution="", guide_change=""))
    for (inc, dim, cat) in sorted(ca ^ cb):
        rows.append(dict(incident_id=inc, level="category", dimension=dim, category=cat,
                         coder_A="coded" if (inc, dim, cat) in ca else "absent",
                         coder_B="coded" if (inc, dim, cat) in cb else "absent", resolution="", guide_change=""))
    pd.DataFrame(rows).to_csv(RESULTS / "disagreements.csv", index=False)
    print(f"incidents: {ids}")
    print(f"dimension status: agreement={p1:.2f}, kappa={k1:.2f} over {len(units)} units")
    print(f"category overlap: Jaccard={jac:.2f} over {len(universe)} labels")
    print(f"{len(rows)} disagreements -> results/disagreements.csv")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

"""Stage 2: turn the hand-coded sheets into the verified source-backed tables.

  data/coding/claims_coder_A.tsv    (hand-coded: incident, dimension, category, status, source#, quote)
  data/coding/incidents_coded.tsv   (hand-coded: organisation type, ransomware basis)
->
  results/claims_verified.csv       every claim + source URL/date; fails if any quote is not verbatim
  results/incident_table.csv        one row per incident with all four dimensions summarised
"""
import pandas as pd

from coding_io import DIMENSIONS, build_table, read_claims
from common import CODING, RESULTS, ROOT, load_record


def main():
    RESULTS.mkdir(exist_ok=True)
    sel = pd.read_csv(ROOT / "data" / "selected_incidents.csv", dtype=str)
    claims = read_claims(CODING / "claims_coder_A.tsv")
    tbl = build_table(claims, sel, coder="A")
    tbl.to_csv(RESULTS / "claims_verified.csv", index=False)
    print(f"{len(tbl)} claims verified verbatim against source text")

    inc = read_claims(CODING / "incidents_coded.tsv")
    bad = build_table(inc.rename(columns={"basis_quote": "supporting_text"}).assign(
        status="reported", dimension="basis", category="basis"), sel, "A")
    inc = inc.merge(sel[["incident_id", "victim", "incident_date", "year", "uuid"]], on="incident_id")
    inc["n_sources"] = [len(load_record(u)["sources"]) for u in inc.uuid]
    rows = []
    for r in inc.itertuples():
        row = dict(incident_id=r.incident_id, victim=r.victim, year=r.year, incident_date=r.incident_date,
                   org_type=r.org_type, country=r.country, ransomware_basis=r.ransomware_basis,
                   n_sources=r.n_sources)
        c = tbl[tbl.incident_id == r.incident_id]
        for dim in DIMENSIONS:
            cd = c[c.dimension == dim]
            if (cd.status == "reported").any():
                row[dim] = "; ".join(sorted(set(cd[cd.status == "reported"].category)))
            elif (cd.status == "reported_absent").any():
                row[dim] = "REPORTED ABSENT: " + "; ".join(sorted(set(cd[cd.status == "reported_absent"].category)))
            else:
                row[dim] = "NOT REPORTED"
        rows.append(row)
    pd.DataFrame(rows).to_csv(RESULTS / "incident_table.csv", index=False)
    print("wrote results/incident_table.csv")


if __name__ == "__main__":
    main()

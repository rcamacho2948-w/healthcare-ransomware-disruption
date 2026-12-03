"""Stage 1: fixed-rule incident selection.

Rule (see README): sector == Healthcare, incident-date in 2020-2023, order each
year's records by SHA-256(uuid) ascending, walk down the order applying the
manual eligibility decisions in data/screening/screening.csv, and keep the first
six eligible records per year.

Outputs
  data/screening/candidate_order.csv  full per-year hash order (reproducible, no judgement)
  data/selected_incidents.csv         the 24 selected incidents
  data/screening/exclusion_log.csv    every record passed over, with the reason
"""
import pandas as pd

from common import PER_YEAR, RAW, ROOT, SCREEN, YEARS, uuid_hash


def candidate_order() -> pd.DataFrame:
    df = pd.read_csv(RAW / "incidents.csv", dtype=str, keep_default_na=False)
    df = df[df["sector"] == "Healthcare"].copy()
    df["year"] = df["incident-date"].str[:4].astype(int)
    df = df[df["year"].isin(YEARS)]
    df["sha256"] = df["uuid"].map(uuid_hash)
    df = df.sort_values(["year", "sha256"])
    df["rank_in_year"] = df.groupby("year").cumcount() + 1
    df = df.rename(columns={"incident-date": "incident_date"})
    return df[["year", "rank_in_year", "uuid", "sha256", "victim", "incident_date", "sources"]]


def main():
    order = candidate_order()
    order.to_csv(SCREEN / "candidate_order.csv", index=False)

    screen = pd.read_csv(SCREEN / "screening.csv", dtype=str, keep_default_na=False)
    dec = screen.set_index("uuid")

    selected, excluded = [], []
    for year, grp in order.groupby("year"):
        kept = 0
        for row in grp.itertuples():
            if kept == PER_YEAR:
                break
            if row.uuid not in dec.index:
                raise SystemExit(f"{year} rank {row.rank_in_year} ({row.victim}) is not screened yet")
            d = dec.loc[row.uuid]
            if d["decision"] == "include":
                kept += 1
                selected.append({"year": year, "slot": kept, "rank_in_year": row.rank_in_year,
                                 "uuid": row.uuid, "victim": row.victim,
                                 "incident_date": row.incident_date})
            else:
                excluded.append({"year": year, "rank_in_year": row.rank_in_year, "uuid": row.uuid,
                                 "victim": row.victim, "reason_code": d["reason_code"],
                                 "reason": d["reason"], "evidence_url": d["evidence_url"]})
        if kept < PER_YEAR:
            raise SystemExit(f"only {kept} eligible records found for {year}")

    sel = pd.DataFrame(selected)
    sel["incident_id"] = [f"H{r.year % 100}-{r.slot}" for r in sel.itertuples()]
    sel.to_csv(ROOT / "data" / "selected_incidents.csv", index=False)
    pd.DataFrame(excluded).to_csv(SCREEN / "exclusion_log.csv", index=False)
    print(sel.to_string(index=False))
    print(f"\n{len(sel)} selected, {len(excluded)} passed over")


if __name__ == "__main__":
    main()

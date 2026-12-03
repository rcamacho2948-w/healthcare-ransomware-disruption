"""Read/verify coding sheets. A claim's supporting_text must appear verbatim
(after whitespace / quote / dash normalisation) in the stored text of the cited source."""
import re
import sys

import pandas as pd

from common import CODING, ROOT, load_record

DIMENSIONS = ["service_affected", "operational_effect", "workaround", "recovery_milestone"]
STATUSES = ["reported", "reported_absent", "not_reported"]


def norm(t: str) -> str:
    t = (t.replace("’", "'").replace("‘", "'").replace("“", '"')
         .replace("”", '"').replace("–", "-").replace("—", "-").replace(" ", " "))
    return re.sub(r"\s+", " ", t).strip().lower()


def read_claims(path) -> pd.DataFrame:
    return pd.read_csv(path, sep="\t" if str(path).endswith(".tsv") else ",", dtype=str,
                       keep_default_na=False)


def build_table(claims: pd.DataFrame, selected: pd.DataFrame, coder: str) -> pd.DataFrame:
    """Attach source URL/date and verify quotes. Raises on any unverifiable quote."""
    uuid = dict(zip(selected.incident_id, selected.uuid))
    cache, rows, errors = {}, [], []
    for r in claims.itertuples(index=False):
        d = r._asdict()
        if r.status == "not_reported":
            d.update(source_url="", source_date="", n_sources=len(_rec(cache, uuid, r.incident_id)["sources"]))
        else:
            rec = _rec(cache, uuid, r.incident_id)
            src = rec["sources"][int(r.src) - 1]
            if norm(r.supporting_text) not in norm(src.get("content", "")):
                errors.append(f"{r.incident_id} src{r.src}: quote not found: {r.supporting_text[:70]!r}")
            d.update(source_url=src["url"], source_date=src.get("date-published", ""),
                     n_sources=len(rec["sources"]))
        d["coder"] = coder
        rows.append(d)
    if errors:
        sys.exit("QUOTE VERIFICATION FAILED\n" + "\n".join(errors))
    return pd.DataFrame(rows)


def _rec(cache, uuid, inc):
    if inc not in cache:
        cache[inc] = load_record(uuid[inc])
    return cache[inc]

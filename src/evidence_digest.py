"""Print a compact evidence digest for incident(s): sources plus sentences that
mention ransomware / care-delivery terms. Used during screening and coding.

usage: python src/evidence_digest.py UUID_PREFIX [--all] [--width N]
"""
import argparse
import re

import pandas as pd

from common import RAW, load_record

KEY = re.compile(r"ransom|encrypt|malware|cyber|lockbit|hive|ryuk|maze|revil|sodinokibi|conti|avaddon|"
                 r"restor|recover|back online|resum|downtime|paper|manual|divert|cancel|reschedul|"
                 r"EHR|electronic|record|imaging|radiolog|laborator|pharmac|appointment|emergency|"
                 r"patient|offline|unavailable|phone|network", re.I)


def sentences(text):
    return re.split(r"(?<=[.!?])\s+|\n+", text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix")
    ap.add_argument("--all", action="store_true", help="print full source text")
    ap.add_argument("--max", type=int, default=14, help="max matching sentences per source")
    a = ap.parse_args()
    df = pd.read_csv(RAW / "incidents.csv", dtype=str, keep_default_na=False)
    row = df[df["uuid"].str.startswith(a.prefix)].iloc[0]
    rec = load_record(row["uuid"])
    print(f"### {rec['victim']}  [{row['uuid']}]  incident-date={rec['incident-date']}  attacker={rec.get('attacker')}")
    for i, s in enumerate(rec["sources"], 1):
        txt = s.get("content", "")
        print(f"\n--- source {i}: {s['url']}  published={s.get('date-published')}  chars={len(txt)}")
        if a.all:
            print(txt)
            continue
        n = 0
        for sent in sentences(txt):
            if KEY.search(sent) and len(sent) > 25:
                print("  *", sent.strip()[:420])
                n += 1
                if n >= a.max:
                    break


if __name__ == "__main__":
    main()

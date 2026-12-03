"""Shared paths and helpers."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SCREEN = ROOT / "data" / "screening"
CODING = ROOT / "data" / "coding"
RESULTS = ROOT / "results"

YEARS = (2020, 2021, 2022, 2023)
PER_YEAR = 6


def uuid_hash(uuid: str) -> str:
    """SHA-256 (hex) of the uuid string, UTF-8 encoded. Defines the sort key."""
    return hashlib.sha256(uuid.encode("utf-8")).hexdigest()


def load_record(uuid: str) -> dict:
    """Detailed JSON record (with stored source text) from incidents.zip."""
    with zipfile.ZipFile(RAW / "incidents.zip") as z:
        return json.loads(z.read(f"incidents/{uuid}.json"))


def double_coded_ids(selected, n=6):
    """Incidents for the inter-coder check: the n selected incidents with the
    smallest SHA-256(uuid) overall (fixed rule, no cherry-picking)."""
    s = selected.copy()
    s["h"] = s["uuid"].map(uuid_hash)
    return list(s.sort_values("h").incident_id.head(n))

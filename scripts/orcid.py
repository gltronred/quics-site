#!/usr/bin/env python3
"""Fetch members' ORCID works and list publication candidates.

    scripts/orcid.py fetch        download public ORCID records into data/cache/orcid/
    scripts/orcid.py candidates   list works with a DOI that are in neither the include
                                  nor the exclude list of data/publications.toml

Stdlib only.
"""
import json
import sys
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "cache" / "orcid"
UA = "quics-site-builder/1.0"


def people():
    with open(ROOT / "data" / "people.toml", "rb") as f:
        return tomllib.load(f)["person"]


def fetch():
    CACHE.mkdir(parents=True, exist_ok=True)
    for p in people():
        url = f"https://pub.orcid.org/v3.0/{p['orcid']}/works"
        req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        (CACHE / f"{p['orcid']}.json").write_bytes(data)
        print(f"{p['name']}: {len(json.loads(data).get('group', []))} works")


def works():
    """Yield (orcid, year, doi, title, journal) for every cached work."""
    for f in sorted(CACHE.glob("*.json")):
        for g in json.loads(f.read_text()).get("group", []):
            w = g["work-summary"][0]
            ids = (w.get("external-ids") or {}).get("external-id", [])
            doi = next((e["external-id-value"].lower() for e in ids if e["external-id-type"] == "doi"), None)
            year = ((w.get("publication-date") or {}).get("year") or {}).get("value", "")
            journal = (w.get("journal-title") or {}).get("value", "")
            yield f.stem, year, doi, w["title"]["title"]["value"], journal


def candidates():
    with open(ROOT / "data" / "publications.toml", "rb") as f:
        pubs = tomllib.load(f)
    known = {d.lower() for d in pubs.get("include", []) + pubs.get("exclude", [])}
    seen = set()
    rows = []
    for orcid, year, doi, title, journal in works():
        if not doi or doi in known or doi in seen:
            continue
        seen.add(doi)
        rows.append((year, doi, title, journal, orcid))
    for year, doi, title, journal, orcid in sorted(rows, reverse=True):
        print(f"{year:4} {doi:45} {title[:80]}  [{orcid}]")
    print(f"\n{len(rows)} candidates. Add each DOI to `include` or `exclude` in data/publications.toml.",
          file=sys.stderr)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "fetch":
        fetch()
    elif cmd == "candidates":
        candidates()
    else:
        sys.exit(__doc__)

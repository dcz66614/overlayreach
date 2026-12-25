#!/usr/bin/env python3
"""Fetch top-2000 Maven Central frame from ecosyste.ms (dependent repos)."""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "overlay-reach-research/0.2"
URL = ("https://packages.ecosyste.ms/api/v1/registries/repo1.maven.org/"
       "packages?sort=dependent_repos_count&order=desc&per_page=1000&page={}")


def main():
    rows = []
    for page in (1, 2):
        req = urllib.request.Request(URL.format(page),
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.load(r)
        print(f"page {page}: {len(data)}", file=sys.stderr)
        for x in data:
            rows.append({
                "name": x["name"],
                "dependent_repos_count": x.get("dependent_repos_count"),
                "dependent_packages_count": x.get("dependent_packages_count"),
                "latest_release_number": x.get("latest_release_number"),
                "latest_release_published_at":
                    x.get("latest_release_published_at"),
                "repository_url": x.get("repository_url"),
            })
        time.sleep(1)
    seen = set()
    frame = []
    for row in rows:
        if row["name"] in seen:
            print("dup", row["name"], file=sys.stderr)
            continue
        seen.add(row["name"])
        frame.append({"rank": len(frame) + 1, **row})
    out = ROOT / "data" / "frame.json"
    out.parent.mkdir(exist_ok=True)
    blob = json.dumps(frame, indent=1).encode()
    out.write_bytes(blob)
    print(len(frame), hashlib.sha256(blob).hexdigest())
    print(frame[0])
    print(frame[-1])


if __name__ == "__main__":
    main()

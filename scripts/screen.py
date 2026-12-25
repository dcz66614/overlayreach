#!/usr/bin/env python3
"""Screen JARs (pilot or census) via range requests; resumable JSONL."""
import argparse
import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from overlay_reach.core import JarParseError, classify, family_signature  # noqa: E402
from overlay_reach.fetch import FetchError, NoMainJar, RateLimited, jar_url, screen_jar  # noqa: E402

BANDS = [(1, 100), (101, 500), (501, 1000), (1001, 2000)]


def pilot_rows(frame, seed=8801, per_band=12):
    rng = random.Random(seed)
    rows = []
    for lo, hi in BANDS:
        band = [r for r in frame if lo <= r["rank"] <= hi]
        rows.extend(rng.sample(band, per_band))
    return sorted(rows, key=lambda r: r["rank"])


def screen_one(row):
    group, artifact = row["name"].split(":", 1)
    version = row["latest_release_number"]
    rec = {"rank": row["rank"], "name": row["name"], "version": version,
           "dependent_repos_count": row["dependent_repos_count"],
           "latest_release_published_at": row["latest_release_published_at"]}
    if not version:
        # ecosyste.ms gap: resolve via Central maven-metadata.xml <release>
        import re as _re, urllib.request as _u
        from overlay_reach.fetch import UA as _UA
        meta = (f"https://repo1.maven.org/maven2/"
                f"{group.replace('.', '/')}/{artifact}/maven-metadata.xml")
        try:
            req = _u.Request(meta, headers={"User-Agent": _UA})
            xml = _u.urlopen(req, timeout=30).read().decode()
            m = _re.search(r"<release>([^<]+)</release>", xml)
            if not m:
                rec["class"] = "no_version"
                return rec
            version = m.group(1)
            rec["version"] = version
            rec["version_source"] = "maven-metadata.xml"
        except Exception as e:
            rec["class"] = "no_version"
            rec["error"] = str(e)[:200]
            return rec
    url = jar_url(group, artifact, version)
    rec["url"] = url
    try:
        entries, manifest, fetched, size = screen_jar(url)
    except RateLimited:
        raise
    except NoMainJar:
        rec["class"] = "no_main_jar"
        return rec
    except FetchError as e:
        rec["class"] = "fetch_error"
        rec["error"] = str(e)[:200]
        return rec
    except JarParseError as e:
        rec["class"] = "parse_error"
        rec["error"] = str(e)[:200]
        return rec
    result = classify(entries, manifest)
    rec.update(result)
    rec["family"] = family_signature(result["overlays"]) or None
    rec["jar_size"] = size
    rec["bytes_fetched"] = fetched
    rec["manifest_multi_release_raw"] = None
    if manifest:
        for line in manifest.replace("\r\n", "\n").split("\n"):
            if line.lower().startswith("multi-release"):
                rec["manifest_multi_release_raw"] = line.strip()
                break
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pilot", "census"], required=True)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    frame = json.loads((ROOT / "data" / "frame.json").read_text())
    rows = pilot_rows(frame) if args.mode == "pilot" else frame
    out = ROOT / "data" / f"{args.mode}.jsonl"
    done = {}
    if out.exists():
        for line in out.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["name"]] = r
    todo = [r for r in rows if r["name"] not in done]
    print(f"{args.mode}: {len(rows)} rows, {len(done)} done, {len(todo)} todo",
          file=sys.stderr)
    lock = threading.Lock()
    stop = threading.Event()
    t0 = time.time()
    with out.open("a") as fh:
        def work(row):
            if stop.is_set():
                return None
            try:
                rec = screen_one(row)
            except RateLimited:
                stop.set()
                print("HTTP 429 HARD STOP", file=sys.stderr)
                return None
            with lock:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
            return rec
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            results = list(ex.map(work, todo))
    if stop.is_set():
        sys.exit(3)
    all_recs = [json.loads(l) for l in out.read_text().splitlines() if l.strip()]
    from collections import Counter
    print(Counter(r["class"] for r in all_recs), f"{time.time()-t0:.0f}s")
    for r in sorted(all_recs, key=lambda x: x["rank"]):
        if r["class"] in ("truly_unresolved", "resolved"):
            print(r["rank"], r["name"], r["version"], r["class"],
                  "nq=", r["n_qualified"], "fam=", r["family"])


if __name__ == "__main__":
    main()

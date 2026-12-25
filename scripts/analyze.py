#!/usr/bin/env python3
"""Compute results/summary.json (single source) from census + pilot."""
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def pct(k, n):
    return round(100.0 * k / n, 2) if n else None


def upstream_of(path):
    """Attribute one qualified overlay path to its upstream library.

    Path-prefix reading of the census overlay list (shaded copies keep
    recognisable package fragments).  Used for the per-artifact upstream
    breakdown of truly_unresolved cases; unrecognised paths are returned
    verbatim under "other" so nothing is silently bucketed.
    """
    p = path.lower()
    if "bouncycastle" in p:
        return "BouncyCastle"
    if "fastdoubleparser" in p or "/fdp/" in p:
        return "FastDoubleParser"
    if "snakeyaml" in p:
        return "SnakeYAML"
    if "tukaani/xz" in p:
        return "XZ"
    if "roaringbitmap" in p:
        return "RoaringBitmap"
    if "springframework" in p:
        return "Spring"
    if "activemq" in p:
        return "ActiveMQ (own)"
    if "tyrus" in p:
        return "Jersey/Tyrus (own)"
    return "other:" + path


def upstream_breakdown(row):
    return dict(sorted(Counter(
        upstream_of(o["path"]) for o in row["overlays"]).items()))


def headline(rows):
    t = sum(r["class"] == "truly_unresolved" for r in rows)
    r_ = sum(r["class"] == "resolved" for r in rows)
    return {"truly": t, "resolved": r_, "denominator": t + r_,
            "pct": pct(t, t + r_)}


def main():
    frame = json.loads((ROOT / "data/frame.json").read_text())
    census = sorted(load_jsonl(ROOT / "data/census.jsonl"),
                    key=lambda r: r["rank"])
    pilot = sorted(load_jsonl(ROOT / "data/pilot.jsonl"),
                   key=lambda r: r["rank"])
    assert len(census) == len(frame) == 2000, (len(census), len(frame))
    assert [r["name"] for r in census] == [r["name"] for r in frame]
    counts = Counter(r["class"] for r in census)
    hl = headline(census)
    qualified = [r for r in census if r["class"] in
                 ("truly_unresolved", "resolved")]
    truly = [r for r in census if r["class"] == "truly_unresolved"]
    resolved = [r for r in census if r["class"] == "resolved"]

    def families(rows):
        fam = defaultdict(list)
        for r in rows:
            fam[r["family"]].append(r["name"])
        return [{"family": k, "n": len(v), "artifacts": sorted(v)}
                for k, v in sorted(fam.items(), key=lambda kv: -len(kv[1]))]

    truly_fams = families(truly)
    bands = {}
    for lo, hi in [(1, 100), (101, 500), (501, 1000), (1001, 2000)]:
        rows = [r for r in census if lo <= r["rank"] <= hi]
        bands[f"{lo}-{hi}"] = {**headline(rows),
                               "qualified_pct_of_band":
                                   pct(headline(rows)["denominator"], len(rows))}
    years = {}
    for label, pred in [("<=2019", lambda y: y <= 2019),
                        ("2020-2022", lambda y: 2020 <= y <= 2022),
                        ("2023-2024", lambda y: 2023 <= y <= 2024),
                        ("2025-2026", lambda y: y >= 2025)]:
        rows = [r for r in qualified
                if r["latest_release_published_at"] and
                pred(int(r["latest_release_published_at"][:4]))]
        years[label] = headline(rows)
    fresh = [r for r in qualified
             if r["latest_release_published_at"] and
             int(r["latest_release_published_at"][:4]) >= 2023]
    errors = [r for r in census if r["class"] in
              ("fetch_error", "parse_error", "no_version")]
    # Manski bounds: all errors truly vs all errors resolved (worst case
    # assumes every error hides a qualified overlay).
    e = len(errors)
    manski = {"errors": e,
              "low_pct": pct(hl["truly"], hl["denominator"] + e),
              "high_pct": pct(hl["truly"] + e, hl["denominator"] + e)}
    # module-info-inclusive calibre: any versioned entry + manifest not
    # enabled, over any versioned entry.  This inflates the denominator
    # (43 -> 155) and therefore *dilutes* the unreachable rate
    # (18.60% -> 6.45%); it does not inflate the headline figure.
    anyv = [r for r in census if r.get("n_versioned", 0) > 0]
    anyv_truly = [r for r in anyv if not r["multi_release_enabled"]]
    module_info_inclusive = {"truly": len(anyv_truly),
                             "denominator": len(anyv),
                             "pct": pct(len(anyv_truly), len(anyv))}
    # dependent-repos weighted headline
    wt = sum(r["dependent_repos_count"] or 0 for r in truly)
    wr = sum(r["dependent_repos_count"] or 0 for r in resolved)
    weighted = {"truly_weight": wt, "resolved_weight": wr,
                "pct": pct(wt, wt + wr)}
    versions = Counter()
    for r in qualified:
        for v in r["versions"]:
            versions[v] += 1
    pilot_counts = Counter(r["class"] for r in pilot)
    audit_path = ROOT / "results" / "manual_audit.json"
    audit = json.loads(audit_path.read_text()) if audit_path.exists() else None
    jvm_path = ROOT / "results" / "jvm_control.json"
    second_path = ROOT / "results" / "second_parser.json"
    summary = {
        "project": "P088 OverlayReach",
        "date": "2026-12-24",
        "frame": {
            "source": "ecosyste.ms repo1.maven.org packages sorted by "
                      "dependent_repos_count desc",
            "n": len(frame),
            "sha256": hashlib.sha256(
                (ROOT / "data/frame.json").read_bytes()).hexdigest(),
            "rank1": frame[0]["name"], "rank2000": frame[-1]["name"],
            "rank2000_dependent_repos": frame[-1]["dependent_repos_count"],
        },
        "pilot": {"n": len(pilot), "seed": 8801,
                  "counts": dict(pilot_counts),
                  "qualified": pilot_counts["truly_unresolved"] +
                  pilot_counts["resolved"]},
        "counts": dict(counts),
        "composition_pct": {k: pct(v, len(census))
                            for k, v in sorted(counts.items())},
        "headline": hl,
        "qualified_prevalence_pct": pct(len(qualified), len(census)),
        "truly_families": truly_fams,
        "n_truly_families": len(truly_fams),
        "largest_truly_family_share_pct":
            pct(truly_fams[0]["n"], len(truly)) if truly else None,
        "resolved_families_n": len(families(resolved)),
        "bands": bands,
        "release_years_qualified": years,
        "fresh_2023plus": headline(fresh),
        "manski_bounds": manski,
        "module_info_inclusive": module_info_inclusive,
        "dependent_repos_weighted": weighted,
        "overlay_versions": {str(k): v for k, v in sorted(versions.items())},
        "truly_upstream_presence": dict(sorted(Counter(
            u for r in truly for u in upstream_breakdown(r)).items())),
        "overlay_classes_truly": sum(r["n_qualified"] for r in truly),
        "overlay_classes_resolved": sum(r["n_qualified"] for r in resolved),
        "bytes_fetched_total": sum(r.get("bytes_fetched", 0) for r in census),
        "jar_bytes_total": sum(r.get("jar_size", 0) for r in census),
        "truly_cases": [{"rank": r["rank"], "name": r["name"],
                         "version": r["version"],
                         "n_qualified": r["n_qualified"],
                         "versions": r["versions"], "family": r["family"],
                         "upstream_breakdown": upstream_breakdown(r),
                         "release": r["latest_release_published_at"]}
                        for r in truly],
        "resolved_cases": [{"rank": r["rank"], "name": r["name"],
                            "version": r["version"],
                            "n_qualified": r["n_qualified"],
                            "versions": r["versions"], "family": r["family"]}
                           for r in resolved],
        "gate": {
            "min_families": 3,
            "families_ok": len(truly_fams) >= 3,
            "not_only_stale": any(
                r["latest_release_published_at"] and
                int(r["latest_release_published_at"][:4]) >= 2023
                for r in truly),
        },
        "audit": audit,
        "jvm_control": json.loads(jvm_path.read_text())
        if jvm_path.exists() else None,
        "second_parser": json.loads(second_path.read_text())
        if second_path.exists() else None,
    }
    summary["gate"]["pass"] = bool(summary["gate"]["families_ok"] and
                                   summary["gate"]["not_only_stale"])
    out = ROOT / "results" / "summary.json"
    out.write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: summary[k] for k in
                      ("counts", "headline", "n_truly_families",
                       "largest_truly_family_share_pct", "gate")}, indent=1))


if __name__ == "__main__":
    main()

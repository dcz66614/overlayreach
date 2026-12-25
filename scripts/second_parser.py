#!/usr/bin/env python3
"""Second-parser control: full download + zipfile reclassification of
every qualified (truly/resolved) JAR; compare with range-parser census."""
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from overlay_reach.cli import classify_local  # noqa: E402
from overlay_reach.fetch import UA  # noqa: E402


def main():
    census = [json.loads(l) for l in
              (ROOT / "data/census.jsonl").read_text().splitlines() if l.strip()]
    qualified = [r for r in census if r["class"] in
                 ("truly_unresolved", "resolved")]
    agree = disagree = 0
    details = []
    import threading
    from concurrent.futures import ThreadPoolExecutor
    done_path = ROOT / "research" / "second_parser_done.jsonl"
    done = {}
    if done_path.exists():
        for l in done_path.read_text().splitlines():
            if l.strip():
                d = json.loads(l); done[d["name"]] = d
    qualified = [r for r in qualified if r["name"] not in done]
    agree = sum(d["ok"] for d in done.values())
    disagree = sum(not d["ok"] for d in done.values())
    details = [d for d in done.values() if not d["ok"]]
    lock = threading.Lock()
    def work(r):
        tmp = ROOT / "research" / f"sp-{threading.get_ident()}.jar"
        return _one(r, tmp, lock, done_path)
    def _one(r, tmp, lock, done_path):
        req = urllib.request.Request(r["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
        tmp.write_bytes(data)
        try:
            again = classify_local(tmp)
        except Exception as e:
            again = {"class": f"error:{e}"}
        ok = again["class"] == r["class"] and \
            again.get("n_qualified") == r["n_qualified"]
        rec = {"name": r["name"], "census": r["class"],
               "second": again["class"], "ok": ok}
        with lock:
            with done_path.open("a") as fh:
                fh.write(json.dumps(rec) + "\n")
        tmp.unlink(missing_ok=True)
        return rec
    with ThreadPoolExecutor(max_workers=6) as ex:
        for rec in ex.map(work, qualified):
            agree += rec["ok"]; disagree += not rec["ok"]
            if not rec["ok"]:
                details.append(rec)
    out = {"n": agree + disagree, "agree": agree, "disagree": disagree,
           "details": details,
           "method": "full download + Python zipfile (independent of "
                     "range/central-directory parser)"}
    (ROOT / "results" / "second_parser.json").write_text(
        json.dumps(out, indent=1))
    print(out)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create P088 Drive folders, upload deliverables, MD5-verify readbacks.
Re-running updates files in place by recorded id (drive/readback.json)."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = "/opt/hatch/bin/hatch_gws_cli"
DRIVE_ROOT = "12ZG_zyoC1bU5-kWLBAHETp4fR2GwduWb"  # agent project auto
ROOT_FILES = ["release/P088_RELEASE.zip", "README.md", "RESULTS_SUMMARY.md",
              "SPEC_FREEZE.md", "UNIT_TEST_REPORT.md",
              "research/NOVELTY_REVIEW.md", "results/summary.json",
              "paper/paper.pdf", "paper/paper.tex",
              "results/manual_audit.json",
              "release/RELEASE_INFO.txt", "review/FINAL_VERDICT_R2.md"]
REVIEW_FILES = ["BRIEF.md", "paper.pdf", "paper.tex", "RESULTS_SUMMARY.md",
                "summary.json", "SPEC_FREEZE.md", "NOVELTY_REVIEW.md",
                "UNIT_TEST_REPORT.md", "core.py", "cli.py", "fetch.py"]


def run(args):
    r = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"{args[:3]} failed: {r.stdout[-500:]} {r.stderr[-500:]}")
    return json.loads(r.stdout)


def create_folder(name, parent):
    out = run(["drive", "files", "create",
               "--params", json.dumps({"ignoreDefaultVisibility": True}),
               "--json", json.dumps({"name": name,
                                     "mimeType": "application/vnd.google-apps.folder",
                                     "parents": [parent]})])
    fid = out.get("id") or (out.get("file") or {}).get("id")
    if not fid:
        raise RuntimeError(f"no folder id for {name}: {out}")
    print(f"folder {name} id={fid}")
    return fid


def verify(path, fid):
    meta = run(["drive", "files", "get", "--params",
                json.dumps({"fileId": fid,
                            "fields": "id,name,md5Checksum,size,parents"})])
    local_md5 = hashlib.md5(path.read_bytes()).hexdigest()
    ok = meta.get("md5Checksum") == local_md5
    print(f"{'OK ' if ok else 'BAD'} {path.name} id={fid} md5={local_md5}")
    return {"name": path.name, "id": fid, "md5": local_md5,
            "drive_md5": meta.get("md5Checksum"), "match": ok,
            "size": path.stat().st_size}


def upload(path, parent):
    out = run(["drive", "+upload", str(path), "--parent", parent,
               "--name", path.name])
    fid = out.get("id") or (out.get("file") or {}).get("id")
    if not fid:
        raise RuntimeError(f"no id in upload response for {path}: {out}")
    return verify(path, fid)


def update(path, file_id):
    run(["drive", "files", "update", "--params",
         json.dumps({"fileId": file_id}), "--upload", str(path)])
    return verify(path, file_id)


def main():
    record_path = ROOT / "drive" / "readback.json"
    if record_path.exists():
        record = json.loads(record_path.read_text())
        folder = record["folder_id"]
        review = record["review_folder_id"]
        root_ids = {e["name"]: e["id"] for e in record.get("root", [])}
        record["root"] = [
            update(ROOT / rel, root_ids[Path(rel).name])
            if Path(rel).name in root_ids else upload(ROOT / rel, folder)
            for rel in ROOT_FILES]
        rev_ids = {e["name"]: e["id"] for e in record.get("review_r1", [])}
        record["review_r1"] = [
            update(ROOT / "handoff" / "final-review-r1" / name, rev_ids[name])
            if name in rev_ids else
            upload(ROOT / "handoff" / "final-review-r1" / name, review)
            for name in REVIEW_FILES]
        if (ROOT / "handoff" / "final-review-r2").exists():
            if "review_r2_folder_id" not in record:
                record["review_r2_folder_id"] = create_folder(
                    "final-review-r2", folder)
            r2 = record["review_r2_folder_id"]
            r2_ids = {e["name"]: e["id"]
                      for e in record.get("review_r2", [])}
            record["review_r2"] = [
                update(ROOT / "handoff" / "final-review-r2" / name,
                       r2_ids[name])
                if name in r2_ids else
                upload(ROOT / "handoff" / "final-review-r2" / name, r2)
                for name in REVIEW_FILES]
    else:
        folder = create_folder("P088-overlayreach", DRIVE_ROOT)
        review = create_folder("final-review-r1", folder)
        record = {"folder_id": folder, "review_folder_id": review}
        record["root"] = [upload(ROOT / rel, folder) for rel in ROOT_FILES]
        record["review_r1"] = [upload(ROOT / "handoff" / "final-review-r1" / name,
                                      review) for name in REVIEW_FILES]
    record_path.write_text(json.dumps(record, indent=1))
    entries = (record["root"] + record["review_r1"] +
               record.get("review_r2", []))
    bad = [e for e in entries if not e["match"]]
    print("folder", folder, "review", record["review_folder_id"],
          "uploads", len(entries), "mismatches", len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

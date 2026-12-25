"""overlay-reach CLI: check one JAR (local file or Maven coordinate).

Exit codes: 1 iff truly_unresolved (qualified multi-release overlay but
no effective `Multi-Release: true`), 0 for any other classified JAR,
2 on fetch/parse failure.  No silent fallback.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from pathlib import Path

from .core import (JarParseError, classify, family_signature,
                   find_manifest_entry)
from .fetch import FetchError, RateLimited, jar_url, screen_jar


def classify_local(path: Path) -> dict:
    data = path.read_bytes()
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise JarParseError(str(e)) from e
    entries = {}
    for info in zf.infolist():
        entries[info.filename] = (info.CRC, info.compress_size,
                                  info.file_size, info.header_offset,
                                  info.compress_type)
    manifest = None
    key = find_manifest_entry(entries)
    if key is not None:
        manifest = zf.read(key).decode("utf-8", "replace")
    result = classify(entries, manifest)
    result["family"] = family_signature(result["overlays"]) or None
    return result


def classify_coordinate(coord: str) -> dict:
    parts = coord.split(":")
    if len(parts) != 3 or not all(parts):
        raise FetchError(f"expected group:artifact:version, got {coord!r}")
    url = jar_url(*parts)
    entries, manifest, fetched, size = screen_jar(url)
    result = classify(entries, manifest)
    result["family"] = family_signature(result["overlays"]) or None
    result["url"] = url
    result["jar_size"] = size
    result["bytes_fetched"] = fetched
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="overlay-reach",
        description="Check whether a JAR's multi-release overlay classes "
                    "are reachable (manifest declares Multi-Release: true).")
    ap.add_argument("target", help="local .jar path or group:artifact:version")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)
    try:
        p = Path(args.target)
        if p.is_file():
            result = classify_local(p)
            label = str(p)
        elif ":" in args.target:
            result = classify_coordinate(args.target)
            label = args.target
        else:
            print(f"error: {args.target!r} is neither a file nor "
                  "group:artifact:version", file=sys.stderr)
            return 2
    except RateLimited:
        print("error: HTTP 429 from Maven Central; stopping", file=sys.stderr)
        return 2
    except (FetchError, JarParseError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"target": label, **result}, indent=1))
    else:
        print(f"{label}: {result['class']}")
        print(f"  multi-release enabled: {result['multi_release_enabled']}")
        print(f"  qualified overlay classes: {result['n_qualified']} "
              f"(versions {result['versions']})")
        if result["class"] == "truly_unresolved":
            print("  overlay classes are present but a standard JVM will "
                  "not select them without 'Multi-Release: true' in the "
                  "manifest main section.")
    return 1 if result["class"] == "truly_unresolved" else 0


if __name__ == "__main__":
    sys.exit(main())

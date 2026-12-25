"""OverlayReach core: multi-release JAR overlay reachability classification.

A JAR is *qualified* when it contains at least one versioned class
``META-INF/versions/N/<path>.class`` (N >= 9) whose baseline entry
``<path>.class`` also exists in the same archive and whose bytes differ
(CRC-32 from the ZIP central directory differs).  Per JEP 238, a standard
JVM only selects versioned entries when the main section of
``META-INF/MANIFEST.MF`` carries ``Multi-Release: true``.  A qualified JAR
without that effective declaration is *truly_unresolved*: its overlay
classes are present but unreachable through standard multi-release
selection.  This measures declared archive structure only; it does not
claim the library fails at runtime (the baseline classes still load).
"""
from __future__ import annotations

import re
import struct
import zlib

VERSIONED_RE = re.compile(r"^META-INF/versions/([1-9][0-9]*)/(.+\.class)$")
MIN_VERSION = 9


class JarParseError(Exception):
    pass


def parse_central_directory(cd: bytes) -> dict:
    """Parse ZIP central directory bytes -> {name: (crc, csize, usize, lho, method)}."""
    entries = {}
    p = 0
    while p + 46 <= len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        f = struct.unpack_from("<HHHHHHIIIHHHHHII", cd, p + 4)
        crc, csize, usize = f[6], f[7], f[8]
        nl, el, cl = f[9], f[10], f[11]
        lho, method = f[15], f[3]
        name = cd[p + 46:p + 46 + nl].decode("utf-8", "replace")
        # ZIP64 sentinel values are not resolved here; caller treats
        # 0xFFFFFFFF sizes/offsets as parse failure (fail-closed).
        if 0xFFFFFFFF in (csize, usize, lho):
            raise JarParseError(f"zip64 entry not supported: {name}")
        entries[name] = (crc, csize, usize, lho, method)
        p += 46 + nl + el + cl
    if not entries:
        raise JarParseError("empty central directory")
    return entries


def find_eocd(tail: bytes, file_size: int):
    """Locate End Of Central Directory in tail bytes.

    Returns (cd_offset, cd_size).  Raises JarParseError if absent or ZIP64.
    """
    i = tail.rfind(b"PK\x05\x06")
    if i < 0 or i + 22 > len(tail):
        raise JarParseError("EOCD not found")
    _disk, _cddisk, _n1, _n2, cd_size, cd_off, _cl = struct.unpack_from(
        "<HHHHIIH", tail, i + 4)
    if cd_size == 0xFFFFFFFF or cd_off == 0xFFFFFFFF:
        raise JarParseError("zip64 EOCD not supported")
    if cd_off + cd_size > file_size:
        raise JarParseError("central directory beyond EOF")
    return cd_off, cd_size


def inflate_entry(data: bytes, method: int) -> bytes:
    if method == 0:
        return data
    if method == 8:
        return zlib.decompress(data, -15)
    raise JarParseError(f"unsupported compression method {method}")


def parse_manifest_main_section(text: str) -> dict:
    """Parse the main section of a JAR manifest (continuation lines joined).

    Attribute names are case-insensitive per the JAR specification; the
    returned dict is keyed by lower-cased name.  Later duplicates in the
    main section overwrite earlier ones (matching java.util.jar behaviour
    of last-wins within a section is not guaranteed; duplicates are also
    reported by the caller via raw text if needed).
    """
    attrs = {}
    current = None
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw == "":
            break  # end of main section
        if raw.startswith(" ") and current is not None:
            attrs[current] += raw[1:]
            continue
        if ": " in raw:
            name, value = raw.split(": ", 1)
        elif raw.endswith(":"):
            name, value = raw[:-1], ""
        else:
            current = None
            continue
        current = name.strip().lower()
        # JEP 238: the Multi-Release value is case-insensitive but must
        # have no preceding/trailing whitespace, so values are NOT
        # stripped here; " true " does not enable multi-release.
        attrs[current] = value
    return attrs


def multi_release_enabled(manifest_text):
    """True iff main section declares Multi-Release: true (case-insensitive)."""
    if manifest_text is None:
        return False
    attrs = parse_manifest_main_section(manifest_text)
    return attrs.get("multi-release", "").lower() == "true"


def qualified_overlays(entries: dict):
    """Return list of qualified overlay dicts from central-directory entries.

    Qualified: versioned class N>=9, baseline same path exists, CRC differs.
    module-info.class has no baseline twin in practice and is excluded by
    the baseline requirement; it is also named explicitly for clarity.
    """
    out = []
    for name, (crc, _cs, _us, _lho, _m) in entries.items():
        m = VERSIONED_RE.match(name)
        if not m:
            continue
        version = int(m.group(1))
        base = m.group(2)
        if version < MIN_VERSION or base == "module-info.class":
            continue
        if base not in entries:
            continue
        if entries[base][0] == crc:
            continue
        out.append({"version": version, "path": base,
                    "versioned_crc": crc, "baseline_crc": entries[base][0]})
    return sorted(out, key=lambda d: (d["version"], d["path"]))


def versioned_entries(entries: dict):
    """All versioned class entries (any N), for composition accounting."""
    out = []
    for name in entries:
        m = VERSIONED_RE.match(name)
        if m:
            out.append({"version": int(m.group(1)), "path": m.group(2)})
    return out


def classify(entries: dict, manifest_text) -> dict:
    """Classify one JAR from its central directory + manifest text (or None).

    Classes:
      truly_unresolved -- qualified overlay, Multi-Release not enabled
      resolved         -- qualified overlay, Multi-Release: true
      overlay_unqualified -- versioned classes exist but none qualified
                          (no baseline twin / identical bytes / N<9 /
                          module-info only)
      no_overlay       -- no versioned class entries at all
    """
    overlays = qualified_overlays(entries)
    any_versioned = versioned_entries(entries)
    enabled = multi_release_enabled(manifest_text)
    if overlays:
        cls = "resolved" if enabled else "truly_unresolved"
    elif any_versioned:
        cls = "overlay_unqualified"
    else:
        cls = "no_overlay"
    return {
        "class": cls,
        "multi_release_enabled": enabled,
        "manifest_present": manifest_text is not None,
        "n_entries": len(entries),
        "n_versioned": len(any_versioned),
        "n_qualified": len(overlays),
        "overlays": overlays,
        "versions": sorted({o["version"] for o in overlays}),
    }


def family_signature(overlays) -> str:
    """Independent-family signature: sorted simple class names of overlays.

    Shaded copies of the same upstream library keep the same simple class
    names under different relocation prefixes, so identical signatures
    across publishers indicate a shared upstream family rather than
    independent defects.
    """
    names = sorted({o["path"].rsplit("/", 1)[-1][:-6] for o in overlays})
    return "+".join(names)

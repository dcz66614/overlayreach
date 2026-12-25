"""Range-request JAR screening against Maven Central.

Only the ZIP tail (EOCD + central directory) and the manifest entry are
fetched; whole JARs are never downloaded.  HTTP 429 is a hard stop.
"""
from __future__ import annotations

import time
import urllib.error
import urllib.request

from .core import (JarParseError, find_eocd_record, find_manifest_entry,
                   inflate_entry, parse_central_directory)

UA = "overlay-reach-research/0.2"
TAIL_BYTES = 65557  # max EOCD comment (65535) + 22


class RateLimited(Exception):
    pass


class FetchError(Exception):
    pass


class NoMainJar(FetchError):
    """HTTP 404 for the main JAR (pom/aar packaging etc.)."""


def jar_url(group: str, artifact: str, version: str) -> str:
    gpath = group.replace(".", "/")
    return (f"https://repo1.maven.org/maven2/{gpath}/{artifact}/"
            f"{version}/{artifact}-{version}.jar")


def _request(url, method="GET", headers=None, timeout=30):
    req = urllib.request.Request(
        url, method=method,
        headers={"User-Agent": UA, **(headers or {})})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RateLimited(url) from e
        if e.code == 404:
            raise NoMainJar(url) from e
        raise FetchError(f"HTTP {e.code} {url}") from e
    except Exception as e:  # timeout, DNS, TLS, reset
        raise FetchError(f"{type(e).__name__}: {e} {url}") from e


def _range_get_counted(url, start, end):
    """Inclusive range GET; returns (slice, bytes_actually_received).

    If the server ignores Range and returns HTTP 200 with the whole body,
    the received byte count is the full body length, not the slice length,
    so bandwidth accounting stays honest.
    """
    with _request(url, headers={"Range": f"bytes={start}-{end}"}) as r:
        data = r.read()
        if r.status == 200:
            return data[start:end + 1], len(data)
        return data, len(data)


def range_get(url, start, end) -> bytes:
    """Inclusive range GET; returns the requested slice."""
    return _range_get_counted(url, start, end)[0]


def suffix_get(url, n):
    """GET last n bytes; returns (data, total_size) via Content-Range."""
    with _request(url, headers={"Range": f"bytes=-{n}"}) as r:
        data = r.read()
        cr = r.headers.get("Content-Range", "")
        if "/" in cr:
            return data, int(cr.rsplit("/", 1)[1])
        return data, len(data)  # server ignored Range / small file


def screen_jar(url, sleep=0.0):
    """Return (entries, manifest_text_or_None, bytes_fetched, jar_size)."""
    tail, size = suffix_get(url, TAIL_BYTES)
    fetched = len(tail)
    tail_start = size - len(tail)
    cd_off, cd_size, cd_count = find_eocd_record(tail, size)
    if cd_off >= tail_start:
        cd = tail[cd_off - tail_start:cd_off - tail_start + cd_size]
        if len(cd) != cd_size:
            raise FetchError(f"short CD in tail {url}")
    else:
        cd, received = _range_get_counted(url, cd_off, cd_off + cd_size - 1)
        fetched += received
        if len(cd) != cd_size:
            raise FetchError(f"short CD read {url}")
    entries = parse_central_directory(cd, expected_count=cd_count)
    manifest = None
    key = find_manifest_entry(entries)
    if key is not None:
        _crc, csize, _usize, lho, method = entries[key]
        # one range covering local header + name/extra + compressed data
        chunk, received = _range_get_counted(
            url, lho, lho + 30 + 512 + csize - 1)
        fetched += received
        if len(chunk) < 30 or chunk[:4] != b"PK\x03\x04":
            raise JarParseError(f"bad local header for manifest {url}")
        nl = int.from_bytes(chunk[26:28], "little")
        el = int.from_bytes(chunk[28:30], "little")
        start = 30 + nl + el
        data = chunk[start:start + csize]
        if len(data) != csize:  # name/extra longer than allowance: refetch
            data, received = _range_get_counted(
                url, lho + start, lho + start + csize - 1)
            fetched += received
            if len(data) != csize:
                raise FetchError(f"short manifest read {url}")
        manifest = inflate_entry(data, method).decode("utf-8", "replace")
    if sleep:
        time.sleep(sleep)
    return entries, manifest, fetched, size

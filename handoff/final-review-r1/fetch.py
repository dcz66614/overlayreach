"""Range-request JAR screening against Maven Central.

Only the ZIP tail (EOCD + central directory) and the manifest entry are
fetched; whole JARs are never downloaded.  HTTP 429 is a hard stop.
"""
from __future__ import annotations

import time
import urllib.error
import urllib.request

from .core import (JarParseError, find_eocd, inflate_entry,
                   parse_central_directory)

UA = "overlay-reach-research/0.1 (contact: jalenbrunson6666@gmail.com)"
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


def head_size(url) -> int:
    with _request(url, method="HEAD") as r:
        n = r.headers.get("Content-Length")
        if n is None:
            raise FetchError(f"no Content-Length {url}")
        return int(n)


def range_get(url, start, end) -> bytes:
    """Inclusive range GET; returns bytes actually received."""
    with _request(url, headers={"Range": f"bytes={start}-{end}"}) as r:
        if r.status == 200:
            data = r.read()
            return data[start:end + 1]
        return r.read()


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
    cd_off, cd_size = find_eocd(tail, size)
    if cd_off >= tail_start:
        cd = tail[cd_off - tail_start:cd_off - tail_start + cd_size]
        if len(cd) != cd_size:
            raise FetchError(f"short CD in tail {url}")
    else:
        cd = range_get(url, cd_off, cd_off + cd_size - 1)
        fetched += len(cd)
        if len(cd) != cd_size:
            raise FetchError(f"short CD read {url}")
    entries = parse_central_directory(cd)
    manifest = None
    key = "META-INF/MANIFEST.MF"
    if key in entries:
        _crc, csize, _usize, lho, method = entries[key]
        # one range covering local header + name/extra + compressed data
        chunk = range_get(url, lho, lho + 30 + 512 + csize - 1)
        fetched += len(chunk)
        if len(chunk) < 30 or chunk[:4] != b"PK\x03\x04":
            raise JarParseError(f"bad local header for manifest {url}")
        nl = int.from_bytes(chunk[26:28], "little")
        el = int.from_bytes(chunk[28:30], "little")
        start = 30 + nl + el
        data = chunk[start:start + csize]
        if len(data) != csize:  # name/extra longer than allowance: refetch
            data = range_get(url, lho + start, lho + start + csize - 1)
            fetched += len(data)
            if len(data) != csize:
                raise FetchError(f"short manifest read {url}")
        manifest = inflate_entry(data, method).decode("utf-8", "replace")
    if sleep:
        time.sleep(sleep)
    return entries, manifest, fetched, size

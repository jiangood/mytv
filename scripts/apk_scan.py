#!/usr/bin/env python3
"""Read-only static scan for the iTV APK review.

This script does NOT execute the APK, contact its servers, or modify it.
It prints hashes, manifest/components/permissions, signing facts, and a
small inventory of URLs/endpoints found in DEX strings.

Usage:
    python3 apk_scan.py /path/to/iTV-v0.3.9-release.apk

Optional dependency:
    pip install androguard
Without androguard it still prints hashes, ZIP layout, and signing-block IDs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import struct
import sys
import zipfile
from collections import Counter

APK_SIG_BLOCK_MAGIC = b"APK Sig Block 42"
SCHEME_IDS = {
    0x7109871A: "v2",
    0xF05368C0: "v3",
    0x1B93AD61: "v3.1",
}


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def md5(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def signing_block_ids(path: str) -> dict:
    """Locate APK Signing Block IDs without validating signatures."""
    with open(path, "rb") as f:
        data = f.read()
    result = {"magic": False, "schemes": [], "block_size": 0}
    eocd = data.rfind(b"PK\x05\x06")
    if eocd == -1 or eocd < 24:
        return result
    cd_offset = struct.unpack_from("<I", data, eocd + 16)[0]
    if cd_offset < 24 or data[cd_offset - 16:cd_offset] != APK_SIG_BLOCK_MAGIC:
        return result
    size = struct.unpack_from("<Q", data, cd_offset - 24)[0]
    start = cd_offset - 8 - size
    blk = data[start:cd_offset]
    result["magic"] = True
    result["block_size"] = size
    for scheme_id, name in SCHEME_IDS.items():
        if blk.find(struct.pack("<I", scheme_id)) != -1:
            result["schemes"].append(name)
    return result


def zip_inventory(path: str) -> dict:
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
    total = sum(i.file_size for i in infos)
    top = Counter()
    for i in infos:
        top[i.filename.split("/")[0]] += i.file_size
    return {
        "entries": len(infos),
        "uncompressed_bytes": total,
        "top_level_bytes": dict(top.most_common(12)),
        "dex": [i.filename for i in infos if i.filename.endswith(".dex")],
        "abis": sorted({i.filename.split("/")[1] for i in infos
                        if i.filename.startswith("lib/") and i.filename.count("/") >= 2}),
    }


def androguard_scan(path: str) -> dict:
    try:
        from androguard.core.apk import APK
        from androguard.core.axml import ARSCParser
        from androguard.util import set_log
        set_log("ERROR")
    except Exception as exc:  # pragma: no cover - optional dependency
        return {"available": False, "error": str(exc)}

    a = APK(path)
    certs = a.get_certificates()
    cert = certs[0] if certs else None
    out = {
        "available": True,
        "package": a.get_package(),
        "app_name": a.get_app_name(),
        "version_name": a.get_androidversion_name(),
        "version_code": a.get_androidversion_code(),
        "min_sdk": a.get_min_sdk_version(),
        "target_sdk": a.get_target_sdk_version(),
        "main_activity": a.get_main_activity(),
        "permissions": sorted(a.get_permissions()),
        "activities": sorted(a.get_activities()),
        "services": sorted(a.get_services()),
        "receivers": sorted(a.get_receivers()),
        "providers": sorted(a.get_providers()),
        "features": sorted(a.get_features()),
        "certificate": None,
    }
    if cert is not None:
        def name(d):
            return ", ".join(f"{k}={v}" for k, v in d.items())
        out["certificate"] = {
            "subject": name(cert.subject.native),
            "issuer": name(cert.issuer.native),
            "sha256": cert.sha256_fingerprint.replace(" ", "").lower(),
            "sha1": cert.sha1_fingerprint.replace(" ", "").lower(),
            "not_before": str(cert["tbs_certificate"]["validity"]["not_before"].native),
            "not_after": str(cert["tbs_certificate"]["validity"]["not_after"].native),
        }
    try:
        out["locales"] = len(ARSCParser(a.get_file("resources.arsc")).get_locales(a.get_package()))
    except Exception:
        out["locales"] = None
    return out


def dex_inventory(path: str) -> dict:
    """Extract URLs, hosts and /v1/ paths from DEX string tables."""
    result = {"urls": set(), "hosts": Counter(), "endpoints": set(), "keywords": Counter()}
    try:
        from androguard.core.dex import DEX
        from androguard.util import set_log
        set_log("ERROR")
    except Exception as exc:  # pragma: no cover
        result["error"] = str(exc)
        return result

    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".dex")]
        for name in names:
            dex = DEX(z.read(name))
            for s in dex.get_strings():
                text = s if isinstance(s, str) else s.get()
                for m in re.finditer(r"https?://[^\s\"'<>\)]+", text):
                    result["urls"].add(m.group(0)[:400])
                    host = re.match(r"https?://([^/]+)", m.group(0))
                    if host:
                        result["hosts"][host.group(1).lower()] += 1
                for m in re.finditer(r"/v1/[A-Za-z0-9_./?=&{}:-]+", text):
                    result["endpoints"].add(m.group(0)[:200])
                low = text.lower()
                for kw in ("addjavascriptinterface", "dexclassloader", "runtime;->exec",
                           "processbuilder", "request_install_packages", "adult_pin",
                           "sessdata", "cleartext", "dlopen", "setclassshutter"):
                    if kw in low:
                        result["keywords"][kw] += 1
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only static scan for the iTV APK review")
    parser.add_argument("apk", help="path to the APK")
    parser.add_argument("--json", action="store_true", help="print one JSON document")
    args = parser.parse_args()

    logging.disable(logging.CRITICAL)
    logging.getLogger("androguard").disabled = True

    report = {
        "file": args.apk,
        "size_bytes": None,
        "sha256": sha256(args.apk),
        "md5": md5(args.apk),
        "signing_block": signing_block_ids(args.apk),
        "zip": zip_inventory(args.apk),
        "androguard": androguard_scan(args.apk),
    }
    import os
    report["size_bytes"] = os.path.getsize(args.apk)

    dex = dex_inventory(args.apk)
    report["dex"] = {
        "urls": sorted(dex.get("urls", []))[:200],
        "top_hosts": dex.get("hosts", Counter()).most_common(60),
        "endpoints": sorted(dex.get("endpoints", set())),
        "keywords": dict(dex.get("keywords", Counter())),
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
        return 0

    ag = report["androguard"]
    print("== file ==")
    print(f"path: {args.apk}")
    print(f"size: {report['size_bytes']} bytes")
    print(f"sha256: {report['sha256']}")
    print(f"md5:    {report['md5']}")

    print("\n== signing ==")
    sb = report["signing_block"]
    print(f"APK Sig Block: {sb['magic']}  size={sb['block_size']}")
    print(f"schemes: {', '.join(sb['schemes']) or 'none/parse-failed'}")

    print("\n== zip ==")
    z = report["zip"]
    print(f"entries: {z['entries']}  uncompressed: {z['uncompressed_bytes']}")
    print(f"dex: {', '.join(z['dex'])}")
    print(f"ABIs: {', '.join(z['abis']) or '(none)'}")
    print("top-level bytes:", z["top_level_bytes"])

    if ag.get("available"):
        print("\n== manifest ==")
        for k in ("package", "app_name", "version_name", "version_code",
                  "min_sdk", "target_sdk", "main_activity", "locales"):
            print(f"{k}: {ag.get(k)}")
        print("\npermissions:")
        for p in ag.get("permissions", []):
            print(f"  - {p}")
        print("\ncomponents:")
        for key in ("activities", "services", "receivers", "providers"):
            print(f"  {key}: {ag.get(key)}")
        cert = ag.get("certificate")
        if cert:
            print("\ncertificate:")
            for k, v in cert.items():
                print(f"  {k}: {v}")
    else:
        print("\n(androguard unavailable: pip install androguard)")

    print("\n== DEX strings ==")
    print("top hosts:")
    for host, count in report["dex"]["top_hosts"]:
        print(f"  {count:3d}  {host}")
    print("\n/v1 endpoints:")
    for ep in report["dex"]["endpoints"]:
        print(f"  {ep}")
    print("\nkeyword hits:")
    for kw, count in report["dex"]["keywords"].items():
        print(f"  {kw}: {count}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Collect public Cloudflare preferred IPs, split by region.

Writes into the repository root (committed back by GitHub Actions with the
built-in GITHUB_TOKEN; no secrets needed):
  preferred_ips_<region>.txt  - per-region pool (hk/sg/jp/us/tw/kr)
  preferred_ips_all.txt       - full deduped pool, one IP per line
  meta.json                   - {"updated_at": ISO-UTC, "total": N, "counts": {...}}

Caps: MAX_PER_REGION = 250, MAX_TOTAL = 1000 (user-set, 2026-11-14).
Only preferred IPs are collected; no complete nodes are harvested and no
subscription is generated (BUILD_SUBSCRIPTION stays off, 2026-11-22).
Sources that fail are skipped and logged; the run still succeeds.
Only the standard library is used.
"""

import datetime
import json
import os
import re
import sys
import urllib.request

IP_RE = re.compile(
    r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}"
    r"(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
)

MAX_PER_REGION = 250
MAX_TOTAL = 1000
BUILD_SUBSCRIPTION = False
REGIONS = ["hk", "sg", "jp", "us", "tw", "kr"]

# (region or None for global, url)
SOURCES = [
    ("hk", "https://bestcf.pages.dev/tiancheng/hk.txt"),
    ("sg", "https://bestcf.pages.dev/tiancheng/sg.txt"),
    ("jp", "https://bestcf.pages.dev/tiancheng/jp.txt"),
    ("us", "https://bestcf.pages.dev/tiancheng/us.txt"),
    ("tw", "https://bestcf.pages.dev/tiancheng/tw.txt"),
    ("kr", "https://bestcf.pages.dev/tiancheng/kr.txt"),
    (None, "https://bestcf.pages.dev/wetest/ipv4.txt"),
    (None, "https://bestcf.pages.dev/uouin/all.txt"),
    (None, "https://bestcf.pages.dev/cfyes/ipv4.txt"),
    (None, "https://bestcf.pages.dev/tiancheng/all.txt"),
    (None, "https://bestcf.pages.dev/vvhan/ipv4.txt"),
    (None, "https://bestcf.pages.dev/nirevil/ipv4.txt"),
    (None, "https://bestcf.pages.dev/xinyitang3/ipv4.txt"),
    (None, "https://raw.githubusercontent.com/svip-s/cloudflare_ip/main/best_ips.txt"),
    (None, "https://raw.githubusercontent.com/svip-s/cloudflare_ip/main/full_ips.txt"),
    (None, "https://raw.githubusercontent.com/love-ztm/cfip/main/best_ips.txt"),
    (None, "https://raw.githubusercontent.com/ymyuuu/IPDB/main/BestCF/bestcfv4.txt"),
    (None, "https://raw.githubusercontent.com/joname1/BestCFip/main/ipv4.txt"),
]


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "ignore")


def valid_ipv4(ip):
    parts = ip.split(".")
    if len(parts) != 4:
        return False
    try:
        return all(0 <= int(p) <= 255 for p in parts)
    except ValueError:
        return False


def collect():
    per_region = {r: set() for r in REGIONS}
    global_pool = set()
    for region, url in SOURCES:
        try:
            body = fetch(url)
        except Exception as exc:  # noqa: BLE001 - log and continue
            print(f"[skip] {url}: {type(exc).__name__}: {exc}", flush=True)
            continue
        ips = {ip for ip in IP_RE.findall(body) if valid_ipv4(ip)}
        print(f"[ok] {url}: {len(ips)} ips", flush=True)
        if region:
            per_region[region] |= ips
        else:
            global_pool |= ips
    capped_region = {}
    for region in REGIONS:
        capped_region[region] = sorted(per_region[region])[:MAX_PER_REGION]
    total = set(global_pool)
    for region in REGIONS:
        total |= set(capped_region[region])
    total_sorted = sorted(total)[:MAX_TOTAL]
    return capped_region, total_sorted


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    per_region, total = collect()
    for region in REGIONS:
        print(f"region {region}: {len(per_region[region])} ips", flush=True)
    print(f"total pool: {len(total)} ips", flush=True)
    if not total:
        print("Error: empty pool, not writing files", file=sys.stderr)
        return 1
    for region in REGIONS:
        with open(os.path.join(out_dir, f"preferred_ips_{region}.txt"), "w") as f:
            f.write("\n".join(per_region[region]) + "\n")
    with open(os.path.join(out_dir, "preferred_ips_all.txt"), "w") as f:
        f.write("\n".join(total) + "\n")
    meta = {
        "updated_at": datetime.datetime.now(datetime.timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total": len(total),
        "counts": {r: len(per_region[r]) for r in REGIONS},
    }
    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote pool files + meta.json, updated_at={meta['updated_at']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Manual recollect trigger 2026-12-24 (app reported unusable; data verified fresh, forcing a new run).

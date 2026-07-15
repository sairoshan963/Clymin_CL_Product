#!/usr/bin/env python3
"""
Fix CLY over-merges: distinct products that collided onto one CLY id (because
`variant` came out empty → identical fingerprint) get their own CLY.

Rule (general, no hardcodes; precision-safe):
  For masters sharing a CLY id, bucket them by CORE product name (brand/size stripped).
    - same core name  -> keep the shared CLY   (a real cross-app unification — preserve it)
    - different name   -> mint a fresh CLY      (split the over-merge)
Splitting is the safe direction: worst case we split a true pair (recall miss),
never merge two different products (a false match).

Rewrites each mapped.json in place (backup already taken) and advances the
master_catalog `next` counter so future mints don't reuse ids.

Run:  python3 fix_cly_collisions.py
"""
import json, os, glob, re
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
CATALOG = os.path.join(INTEL, "master_catalog.json")


def core_name(display_name):
    """product name only — drop the ' · <size>' suffix, lowercase, squeeze spaces."""
    s = re.sub(r"\s*·.*$", "", display_name or "").lower()
    return re.sub(r"\s+", " ", s).strip()


def main():
    cat = json.load(open(CATALOG))
    next_n = cat.get("next", 1)

    # gather every master (with a handle back to its file)
    files = sorted(glob.glob(os.path.join(INTEL, "*", "*", "mapped.json")))
    by_cly = defaultdict(list)          # cly -> [(file, master), ...]
    loaded = {}
    for f in files:
        ms = json.load(open(f))
        loaded[f] = ms
        for m in ms:
            by_cly[m["master_id"]].append((f, m))

    splits = 0
    for cly, entries in by_cly.items():
        if len(entries) < 2:
            continue
        # bucket by core name; first-seen name keeps the original CLY
        keep_name = core_name(entries[0][1].get("display_name"))
        name_to_cly = {keep_name: cly}
        for f, m in entries:
            nm = core_name(m.get("display_name"))
            if nm not in name_to_cly:
                new_cly = f"CLY{next_n:07d}"
                next_n += 1
                name_to_cly[nm] = new_cly
                splits += 1
            m["master_id"] = name_to_cly[nm]

    # write back
    for f, ms in loaded.items():
        json.dump(ms, open(f, "w"), indent=2, ensure_ascii=False)

    cat["next"] = next_n
    json.dump(cat, open(CATALOG, "w"), indent=2)

    print(f"masters scanned      : {sum(len(v) for v in by_cly.values())}")
    print(f"colliding CLY groups : {sum(1 for v in by_cly.values() if len(v) > 1)}")
    print(f"NEW CLY ids minted   : {splits}  (over-merges split into distinct products)")
    print(f"catalog next advanced -> {next_n}")


if __name__ == "__main__":
    main()

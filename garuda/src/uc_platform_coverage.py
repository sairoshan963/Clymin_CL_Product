#!/usr/bin/env python3
"""
PLATFORM COVERAGE COMPARISON (Yash): "See which of the 3 platforms carry you vs each competitor."
A brand × platform PRESENCE matrix per segment: is each brand on Blinkit / Instamart / Zepto, and how its
coverage compares to the segment's rivals. Single-snapshot, buildable now. Counting/presence report → honest
rule caveat (a missing platform could be a scrape miss, not a true absence). Buyer: E-commerce / Sales head.
Run: GARUDA_CATEGORY=<cat> python3 uc_platform_coverage.py  → UC_PLATFORM_COVERAGE.csv
"""
import os, json
from collections import defaultdict
from uc_common import load_all, write_csv

APPS = ("blinkit", "instamart", "zepto")
ctx = load_all(); CAT = ctx["category"]
_af = os.path.join(ctx["catdir"], "_brand_aliases.json")
ALIAS = {k.lower(): v for k, v in json.load(open(_af)).items()} if os.path.exists(_af) else {}
def canon(raw): return ALIAS.get((raw or "").strip().lower(), (raw or "").strip())

# per (subcategory, brand): set of apps with >=1 in-stock listing
present = defaultdict(lambda: defaultdict(set))
for pr in ctx["products"]:
    b = canon(pr["brand"])
    if not b: continue
    for a, d in pr["apps"].items():
        if d.get("in_stock", True) and d.get("price"):
            present[pr["subcategory"]][b].add(a)

rows = []
for sub in sorted(present):
    brands = present[sub]
    avg = round(sum(len(v) for v in brands.values()) / len(brands), 1) if brands else 0   # segment avg coverage
    on_app = {a: {br for br, aps in brands.items() if a in aps} for a in APPS}             # app → brands present (for rivals-on-missing)
    for b in sorted(brands, key=lambda x: (-len(brands[x]), x)):
        on = brands[b]
        n = len(on)
        miss = [a for a in APPS if a not in on]
        vs = ("above segment avg" if n > avg else ("below segment avg — under-listed vs rivals" if n < avg else "at segment avg"))
        # for each MISSING app, the rivals that ARE there (Yash: "platforms where rivals are present but you aren't")
        rom = []
        for a in miss:
            others = sorted(on_app[a] - {b})
            if others:
                rom.append(f"{a}: " + ", ".join(others[:6]) + (f" +{len(others)-6} more" if len(others) > 6 else ""))
        rows.append({
            "pincode": ctx["pincode"], "city": ctx["city"], "snapshot_date": ctx["snapshot_date"],
            "subcategory": sub.replace("-", " ").title(), "brand": b,
            "blinkit": "✓" if "blinkit" in on else "—", "instamart": "✓" if "instamart" in on else "—",
            "zepto": "✓" if "zepto" in on else "—", "platforms_count": n,
            "missing_platforms": ", ".join(miss) if miss else "(on all 3)",
            "rivals_on_missing": " · ".join(rom) if rom else "",
            "vs_segment": f"{vs} (seg avg {avg}/3)",
            "data_caveat": "presence = a listing we scraped; a missing platform could be a scrape gap, not a true absence",
        })

rows.sort(key=lambda r: (r["subcategory"], -r["platforms_count"], r["brand"]))
COLS = ["pincode", "city", "snapshot_date", "subcategory", "brand", "blinkit", "instamart", "zepto",
        "platforms_count", "missing_platforms", "rivals_on_missing", "vs_segment", "data_caveat"]
write_csv(ctx["catdir"], "UC_PLATFORM_COVERAGE.csv", COLS, rows)
from collections import Counter as _C
pc = _C(r["platforms_count"] for r in rows)
print(f"[{CAT}] Platform coverage: {len(rows)} brand×segment rows · on-N-platforms {dict(sorted(pc.items()))} → UC_PLATFORM_COVERAGE.csv")

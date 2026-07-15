#!/usr/bin/env python3
"""
Garuda · MATCHED + UNSURE product list — the actual products, not just counts.
  status = matched → a certified cross-app match (both judges agreed); shows each app's price
  status = unsure  → a cross-app pair HELD because the price gap across apps was too large to trust
                     (flag "prices disagree N%") — listed with the reason so a human can verify.

Writes garuda-intel/MATCHED_AND_UNSURE.csv (one row per product), sorted category → subcategory → status.
Run: python3 matched_and_unsure.py
"""
import json, os, csv
import subcategories as SC

ROOT = SC.ROOT
APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})

def load(p): return json.load(open(p)) if os.path.exists(p) else []

rows = []
for cat in cats:
    for sub in sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat):
        d = SC.out_dir(sub)
        # clean index: (platform, source_id) -> record
        idx = {}
        for a in APPS:
            for r in load(os.path.join(d, f"{a}_clean.json")):
                idx[(a, str(r.get("source_id")))] = r

        # ---- MATCHED: from _shown_groups.json (each group = one certified product across apps) ----
        for grp in load(os.path.join(d, "_shown_groups.json")):
            members = [(p, idx.get((p, str(sid)))) for p, sid in grp]
            members = [(p, r) for p, r in members if r]
            if not members:
                continue
            name = max((r.get("name") or "" for _, r in members), key=len)
            brand = next((r.get("brand") for _, r in members if r.get("brand")), "")
            price = {p: r.get("price") for p, r in members}
            rows.append(dict(category=cat, subcategory=sub, status="matched", product=name, brand=brand,
                             blinkit_price=price.get("blinkit", ""), instamart_price=price.get("instamart", ""),
                             zepto_price=price.get("zepto", ""),
                             apps_matched="+".join(sorted({p for p, _ in members})), note=""))

        # ---- UNSURE: from mapped.json (cross-app pair flagged "prices disagree") ----
        for m in load(os.path.join(d, "mapped.json")):
            if m.get("n_platforms", 0) >= 2 and "prices disagree" in (m.get("flag_reason") or ""):
                mm = m.get("matches", {})
                rows.append(dict(category=cat, subcategory=sub, status="unsure",
                                 product=m.get("display_name", ""), brand=m.get("brand", ""),
                                 blinkit_price=(mm.get("blinkit") or {}).get("price", ""),
                                 instamart_price=(mm.get("instamart") or {}).get("price", ""),
                                 zepto_price=(mm.get("zepto") or {}).get("price", ""),
                                 apps_matched="+".join(sorted(mm.keys())), note=m.get("flag_reason", "")))

out = os.path.join(ROOT, "garuda-intel", "MATCHED_AND_UNSURE.csv")
cols = ["category", "subcategory", "status", "product", "brand",
        "blinkit_price", "instamart_price", "zepto_price", "apps_matched", "note"]
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

nm = sum(1 for r in rows if r["status"] == "matched"); nu = sum(1 for r in rows if r["status"] == "unsure")
print(f"MATCHED_AND_UNSURE.csv → {len(rows)} rows  ({nm} matched · {nu} unsure)")
print("\n--- sample matched ---")
for r in [r for r in rows if r["status"] == "matched"][:6]:
    print(f"  [{r['subcategory'][:16]:16}] {r['product'][:40]:40} BL={r['blinkit_price']} IN={r['instamart_price']} ZE={r['zepto_price']} ({r['apps_matched']})")
print("--- sample unsure ---")
for r in [r for r in rows if r["status"] == "unsure"][:6]:
    print(f"  [{r['subcategory'][:16]:16}] {r['product'][:34]:34} BL={r['blinkit_price']} IN={r['instamart_price']} ZE={r['zepto_price']} — {r['note']}")
print(f"\n→ wrote {os.path.relpath(out, ROOT)}")

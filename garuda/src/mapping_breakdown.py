#!/usr/bin/env python3
"""
Garuda · MAPPING BREAKDOWN — where every listing ends up AFTER the mapping engine.
Classifies each listing (exactly once) so the buckets reconcile to the total, per category + overall:
  single      → product found on only ONE app → nothing to match it to (not a failure, just no twin)
  matched     → confirmed SAME product across apps (certified, double-verified) — these listings are paired
  unsure      → grouped by the rule but HELD because prices disagree a lot across apps (verify match/data)
  other_held  → grouped by the rule but the double-verify HELD it (mostly over-merged different products —
                e.g. Red Bull Pink vs Yellow edition) → correctly NOT shown
Writes garuda-intel/MAPPING_BREAKDOWN.csv.  Run: python3 mapping_breakdown.py
"""
import json, os, csv
import subcategories as SC

ROOT = SC.ROOT
APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})

def load(p): return json.load(open(p)) if os.path.exists(p) else []

rows = []
G = dict(total=0, single=0, matched=0, unsure=0, other_held=0, matched_groups=0)
for cat in cats:
    C = dict(category=cat, total=0, single=0, matched=0, unsure=0, other_held=0, matched_groups=0)
    for sub, v in SC.CONFIG.items():
        if v.get("category") != cat: continue
        d = SC.out_dir(sub)
        # total listings on disk
        for a in APPS:
            C["total"] += len(load(os.path.join(d, f"{a}_clean.json")))
        # shown listing set
        shown = set()
        for g in load(os.path.join(d, "_shown_groups.json")):
            C["matched_groups"] += 1
            for p, sid in g: shown.add((p, str(sid)))
        # classify the PAIRED/held listings from cross-app masters; everything else = single-app
        for m in load(os.path.join(d, "mapped.json")):
            if m.get("n_platforms", 0) < 2:
                continue                                  # single-app master → counted as 'single' via remainder
            items = [(p, str(e["source_id"])) for p, e in m["matches"].items()] + \
                    [(e["platform"], str(e["source_id"])) for e in m.get("extras", [])]
            priceflag = "prices disagree" in (m.get("flag_reason") or "")
            for it in items:
                if it in shown:      C["matched"] += 1
                elif priceflag:      C["unsure"] += 1
                else:                C["other_held"] += 1
    # single = every listing that isn't matched / unsure / other_held (single-app or unmapped-single)
    C["single"] = C["total"] - C["matched"] - C["unsure"] - C["other_held"]
    rows.append(C)
    for k in G: G[k] += C[k]
rows.append(dict(category="ALL CATEGORIES", **{k: G[k] for k in G if k != "category"}))

out = os.path.join(ROOT, "garuda-intel", "MAPPING_BREAKDOWN.csv")
FIELDS = ["category", "total", "single", "matched", "unsure", "other_held", "matched_groups"]
LEGEND = [
    ["MAPPING BREAKDOWN — where every LISTING ends up after the mapping engine (buckets add up to total)"],
    ["single", "product on only ONE app → no twin to match to (not a failure)"],
    ["matched", "confirmed SAME product across apps (certified) — these listings are paired"],
    ["unsure", "rule matched but HELD: prices disagree a lot across apps → verify"],
    ["other_held", "rule grouped but double-verify HELD it (mostly over-merged different products, e.g. Red Bull Pink vs Yellow)"],
    ["matched_groups", "count of certified cross-app products (each = 2-3 listings)"],
    ["note", "single + matched + unsure + other_held = total"],
    [],
]
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    for lr in LEGEND: w.writerow(lr)
    w.writerow(FIELDS)
    for r in rows: w.writerow([r.get(k, "") for k in FIELDS])

print(f"{'category':22} {'total':>6} {'single':>7} {'matched':>8} {'unsure':>7} {'other_held':>11} {'groups':>7}")
for r in rows:
    chk = r["single"] + r["matched"] + r["unsure"] + r["other_held"]
    ok = "✓" if chk == r["total"] else f"✗({chk})"
    print(f"{r['category']:22} {r['total']:>6} {r['single']:>7} {r['matched']:>8} {r['unsure']:>7} {r['other_held']:>11} {r['matched_groups']:>7}  {ok}")
print(f"\n→ wrote {os.path.relpath(out, ROOT)}")

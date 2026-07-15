#!/usr/bin/env python3
"""
Garuda · per-subcategory STAGE_COUNTS.csv — a tiny file (in each subcat folder, next to clean/normalized/mapped)
showing how the count flows through the pipeline stage by stage:
  Stage 1 CLEAN     → listings per app + total
  Stage 2 NORMALIZE → normalized products
  Stage 3 MATCH     → mapped products (masters) · cross-app candidates · single-app
  Stage 4 VERIFY    → matched (shown) · unsure · other-held
Writes garuda-intel/<cat>/<subcat>/STAGE_COUNTS.csv. Run: python3 make_stage_counts_csv.py
"""
import json, os, csv
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")
def load(p): return json.load(open(p)) if os.path.exists(p) else []
def n(p): d = load(p); return len(d) if isinstance(d, list) else 0

nfiles = 0
for sub, v in SC.CONFIG.items():
    if not v.get("category"): continue
    d = SC.out_dir(sub)
    clean = {a: n(os.path.join(d, f"{a}_clean.json")) for a in APPS}
    total = sum(clean.values())
    if total == 0: continue
    normalized = n(os.path.join(d, "normalized.json"))
    masters = load(os.path.join(d, "mapped.json"))
    crossapp = sum(1 for m in masters if m.get("n_platforms", 0) >= 2)
    single = sum(1 for m in masters if m.get("n_platforms", 0) == 1)
    shown_groups = load(os.path.join(d, "_shown_groups.json"))
    shownset = set((p, str(s)) for g in shown_groups for p, s in g)
    matched = len(shown_groups)
    unsure = sum(1 for m in masters if m.get("n_platforms", 0) >= 2
                 and not all((p, str(e["source_id"])) in shownset for p, e in m["matches"].items())
                 and "prices disagree" in (m.get("flag_reason") or ""))
    other = sum(1 for m in masters if m.get("n_platforms", 0) >= 2
                and not all((p, str(e["source_id"])) in shownset for p, e in m["matches"].items())
                and "prices disagree" not in (m.get("flag_reason") or ""))
    rows = [
        ("Stage 1 · CLEAN", "total listings", total),
        ("Stage 1 · CLEAN", "blinkit", clean["blinkit"]),
        ("Stage 1 · CLEAN", "instamart", clean["instamart"]),
        ("Stage 1 · CLEAN", "zepto", clean["zepto"]),
        ("Stage 2 · NORMALIZE", "normalized products", normalized),
        ("Stage 3 · MATCH", "mapped products (masters)", len(masters)),
        ("Stage 3 · MATCH", "cross-app candidates (2+ apps)", crossapp),
        ("Stage 3 · MATCH", "single-app products", single),
        ("Stage 4 · VERIFY", "matched (certified/shown)", matched),
        ("Stage 4 · VERIFY", "unsure (price-gap held)", unsure),
        ("Stage 4 · VERIFY", "other-held (judge-held)", other),
    ]
    with open(os.path.join(d, "STAGE_COUNTS.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["stage", "metric", "count"]); w.writerows(rows)
    nfiles += 1
print(f"wrote STAGE_COUNTS.csv in {nfiles} subcat folders")
print("\n--- sample: cold-drinks-juices/soft-drinks ---")
for r in csv.reader(open(os.path.join(SC.out_dir("soft-drinks"), "STAGE_COUNTS.csv"))):
    print("  " + " | ".join(r))

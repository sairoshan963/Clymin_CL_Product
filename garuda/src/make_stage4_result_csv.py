#!/usr/bin/env python3
"""
Garuda · STAGE-4 RESULT CSV — every product labelled with its post-verify bucket, ONE FILE PER SUBCATEGORY
(sits next to blinkit_clean.csv / normalized.csv / mapped.csv in each subcat folder).
Writes garuda-intel/<category>/<subcat>/STAGE4_RESULT.csv: one row per product (cross-app group OR single):
  matched     · certified cross-app match (in _shown_groups)
  unsure      · cross-app pair HELD on a big price gap
  other-held  · cross-app pair the judges HELD (over-merged / likely different)
  single      · product on only one app (no cross-app twin)
Columns give per-app prices + reason so you can eyeball the whole Stage-4 outcome. Run: python3 make_stage4_result_csv.py
"""
import json, os, csv
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
def load(p): return json.load(open(p)) if os.path.exists(p) else []

COLS = ["category", "subcategory", "status", "product", "brand", "apps",
        "blinkit_price", "instamart_price", "zepto_price", "master_id", "reason"]
grand = {"matched": 0, "unsure": 0, "other-held": 0, "single": 0}
from collections import Counter
n_files = 0
for cat in cats:
    for sub in sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat):
        d = SC.out_dir(sub)
        idx = {}
        for a in APPS:
            for r in load(os.path.join(d, f"{a}_clean.json")): idx[(a, str(r["source_id"]))] = r
        masters = load(os.path.join(d, "mapped.json"))
        if not idx and not masters:
            continue
        rows = []
        mid = {}
        for m in masters:
            info = (m.get("master_id", ""), m.get("display_name", ""), m.get("brand", ""))
            for p, e in m["matches"].items(): mid[(p, str(e["source_id"]))] = info
            for e in m.get("extras", []): mid[(e["platform"], str(e["source_id"]))] = info
        shown_groups = load(os.path.join(d, "_shown_groups.json"))
        shown = set()
        for g in shown_groups:
            for p, sid in g: shown.add((p, str(sid)))

        def mkrow(items, status, reason, name, brand, master_id=""):
            price = {p: (idx.get((p, sid), {}) or {}).get("price") for p, sid in items}
            grand[status] += 1
            return dict(category=cat, subcategory=sub, status=status, product=name, brand=brand,
                        apps="+".join(p for p, _ in items), master_id=master_id, reason=reason,
                        blinkit_price=price.get("blinkit", ""), instamart_price=price.get("instamart", ""),
                        zepto_price=price.get("zepto", ""))

        # matched = the ACTUAL certified matches (from _shown_groups → 587 total, consistent everywhere)
        for g in shown_groups:
            items = [(p, str(sid)) for p, sid in g]
            master_id, nm, br = next((mid.get(it) for it in items if mid.get(it)), ("", "", ""))
            nm = nm or max(((idx.get(it, {}) or {}).get("name") or "" for it in items), key=len)
            rows.append(mkrow(items, "matched", "certified cross-app match", nm, br, master_id))
        # held (unsure / other-held) = cross-app masters NOT fully shown; single = one-app masters
        for m in masters:
            items = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
            nm = m.get("display_name") or next(((idx.get(it, {}) or {}).get("name") for it in items), "")
            if m.get("n_platforms", 0) == 1:
                rows.append(mkrow(items, "single", "on one app only", nm, m.get("brand", ""), m.get("master_id", "")))
            elif all(it in shown for it in items):
                continue                                            # already emitted as matched above
            elif "prices disagree" in (m.get("flag_reason") or ""):
                rows.append(mkrow(items, "unsure", m.get("flag_reason", ""), nm, m.get("brand", ""), m.get("master_id", "")))
            else:
                rows.append(mkrow(items, "other-held", "judge-held (over-merged / likely different)", nm, m.get("brand", ""), m.get("master_id", "")))
        out = os.path.join(d, "STAGE4_RESULT.csv")
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
            w.writerows(sorted(rows, key=lambda r: r["status"]))
        n_files += 1
        c = Counter(r["status"] for r in rows)
        print(f"  {cat}/{sub:24} matched={c['matched']:3} unsure={c['unsure']:2} other={c['other-held']:3} single={c['single']:4}")
print(f"\n{n_files} per-subcat STAGE4_RESULT.csv files written · TOTAL {dict(grand)}")

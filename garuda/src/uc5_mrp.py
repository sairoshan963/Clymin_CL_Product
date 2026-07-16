#!/usr/bin/env python3
"""
USE CASE UC5 · Fake-discount / MRP-inflation detection.
Yash: "Catch products where MRP is set high just to show a big 'discount'." Data: MRP, selling price, discount%, brand.
METHOD (fixed after QA uc5-wrong-direction): MRP should be IDENTICAL across apps for the SAME certified product.
The "true" MRP = the CONSENSUS (the value >=2 apps agree on). An app is "inflating" ONLY if its MRP is ABOVE that
consensus AND it shows a real discount off its own inflated MRP (that's the fake-discount move). If NO consensus
exists (e.g. only 2 apps and they disagree), we CANNOT tell which is true -> mark UNRESOLVED and route to AI-verify,
never blame an app that may be at the correct MRP. Every flagged/unresolved row -> AI-verify layer.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc5_mrp.py
"""
from collections import Counter
from uc_common import load, write_csv, dump_verify, ai_verdict, ai_verdict2, ai_status2, unit_for
from uc_guards import thresholds_for

ctx = load()
_T = thresholds_for("UC5", ctx["category"])
rows = []; flagged = []
for pr in ctx["products"]:
    mrp = {}; price = {}
    for p, a in pr["apps"].items():
        if a["mrp"] and a["mrp"] > 0 and p not in mrp: mrp[p] = a["mrp"]
        if a["price"] and a["price"] > 0 and p not in price: price[p] = a["price"]
    if len(mrp) < 2: continue                              # need MRP on 2+ apps to compare
    vals = list(mrp.values()); lo, hi = min(vals), max(vals)
    infl_pct = round((hi - lo) / lo * 100) if lo else 0
    cnt = Counter(vals); topval, topn = cnt.most_common(1)[0]
    consensus = topval if topn >= 2 else None              # a "true" MRP needs >=2 apps agreeing

    def disc(p): return round((mrp[p] - price[p]) / mrp[p] * 100) if price.get(p) and mrp[p] else None
    verdict = "consistent"; flag = "clean"; inflated_app = ""; true_mrp = consensus
    if infl_pct < _T["inflated"]:
        verdict = "consistent"
    elif consensus is None:
        # apps disagree with no majority -> cannot attribute; ask, don't accuse (the old bug blamed the higher)
        verdict = "MRP disagrees — which is true? (unresolved)"; flag = "VERIFY"
    else:
        # inflating app = MRP above consensus AND showing a real discount off its own high MRP (the fake move)
        above = [p for p in mrp if mrp[p] > consensus * 1.05]
        fake = [p for p in above if (disc(p) or 0) >= 10]
        if fake:
            inflated_app = ",".join(sorted(fake))
            verdict = f"MRP inflated on {inflated_app}"; flag = "VERIFY" if infl_pct >= _T["verify"] else "clean"
        elif above:
            verdict = "higher MRP but no discount shown (not a fake discount)"
        else:
            verdict = "minor MRP variance"
    row = {**pr,
           "format": "multipack" if pr.get("is_multipack") else "single",   # explicit single vs pack-of-N (clarity)
           "measure": unit_for(ctx, pr["subcategory"])[2],   # ml (volume) or g (weight) — so sizes aren't bare numbers
           "blinkit_price": price.get("blinkit", ""), "blinkit_mrp": mrp.get("blinkit", ""),
           "instamart_price": price.get("instamart", ""), "instamart_mrp": mrp.get("instamart", ""),
           "zepto_price": price.get("zepto", ""), "zepto_mrp": mrp.get("zepto", ""),
           "true_mrp_consensus": true_mrp if true_mrp is not None else "(no consensus)",
           "highest_mrp": hi, "inflated_app": inflated_app, "mrp_inflation_pct": infl_pct,
           "verdict": verdict, "flag": flag}
    if pr.get("pack_mismatch"):        # RULE: different pack sizes across apps → MRP gap is a pack artifact, not fakery
        row["verdict"] = "⚠ PACK MISMATCH — apps list different pack sizes; MRP gap not comparable — " + verdict
        row["flag"] = "VERIFY"
    # AI double-verify runs on the FINAL flag/verdict state (incl. pack-mismatch) — else a shown VERIFY row has no verdict.
    _risky = row["flag"] == "VERIFY" or "inflated" in verdict.lower() or "unresolved" in verdict.lower() or "disagree" in verdict.lower()
    row["ai_check"] = ai_status2(ai_verdict("UC5", ctx["category"], pr.get("cly_id")),
                                 ai_verdict2("UC5", ctx["category"], pr.get("cly_id"))) if _risky else ""
    if row["flag"] == "VERIFY" and not row["ai_check"]: row["ai_check"] = "unverified"   # never blank on a flagged row
    if not pr.get("pack_mismatch") and row["ai_check"] == "artifact":
        row["verdict"] = "⚠ AI: likely bad match/pack mixup, not a real fake discount — " + verdict
    rows.append(row)
    if flag == "VERIFY" or verdict.startswith("MRP inflated") or "unresolved" in verdict:
        flagged.append({"cly_id": pr["cly_id"], "subcategory": pr["subcategory"], "brand": pr["brand"],
                        "product": pr["product"], "mrps": mrp, "consensus": true_mrp, "inflation_pct": infl_pct,
                        "verdict": verdict, "reason": "MRP inflation / disagreement — real fake-discount vs match/pack/scrape error?"})

rows.sort(key=lambda r: -r["mrp_inflation_pct"])
COLS = ["cly_id", "pincode", "city", "snapshot_date", "subcategory", "brand", "product",
        "format", "measure", "unit_size", "pack_count", "pack_size",
        "blinkit_price", "blinkit_mrp", "instamart_price", "instamart_mrp", "zepto_price", "zepto_mrp",
        "true_mrp_consensus", "highest_mrp", "inflated_app",
        "mrp_inflation_pct", "verdict", "flag", "ai_check"]
write_csv(ctx["catdir"], "UC5_FAKE_DISCOUNT.csv", COLS, rows)
n = dump_verify(ctx["catdir"], "uc5", flagged)             # AI-VERIFY layer (was missing — policy fix)
infl = sum(1 for r in rows if r["verdict"].startswith("MRP inflated"))
unres = sum(1 for r in rows if "unresolved" in r["verdict"])
print(f"[{ctx['category']}] UC5: {len(rows)} products (MRP on 2+ apps) · {infl} inflated · {unres} unresolved(→ask) · 🔔 {n} → AI-verify → UC5_FAKE_DISCOUNT.csv")

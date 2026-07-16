#!/usr/bin/env python3
"""
USE CASE UC2 · Cross-platform price parity.
Yash: "Flag when the SAME product of yours is priced differently on Blinkit vs Instamart vs Zepto."
Runs on CERTIFIED matches only (inherits the match's trust). OOS apps excluded, not called absent.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc2_parity.py
"""
import json, os
from uc_common import load, price_view, write_csv, ai_verdict, ai_verdict2, ai_status2, unit_for
from uc_guards import thresholds_for

ctx = load()
_T = thresholds_for("UC2", ctx["category"])
rows = []
for pr in ctx["products"]:
    valid, oos = price_view(pr)
    if len(valid) < 2: continue                       # need 2+ real prices to compare
    lo_p = min(valid, key=valid.get); hi_p = max(valid, key=valid.get)
    lo, hi = valid[lo_p], valid[hi_p]
    gap_rs = hi - lo; gap_pct = round(gap_rs / lo * 100) if lo else 0
    flag = "VERIFY" if gap_pct >= _T["verify"] else "clean"     # big gap → real promo OR match/pack error → AI-verify
    verdict = "big gap" if gap_pct >= _T["big_gap"] else ("gap" if gap_pct >= _T["gap"] else "consistent")
    note = "" if not oos else f"OOS on {','.join(oos)} (excluded)"
    if pr.get("pack_mismatch"):        # RULE: apps carry different pack sizes → gap is a pack artifact → force VERIFY
        flag = "VERIFY"
        note = ("⚠ PACK MISMATCH — apps list different pack sizes; this gap is not a like-for-like comparison. " + note).strip()
    # AI double-verify runs on the FINAL flag state (incl. pack-mismatch rows) — else a shown VERIFY row has no verdict.
    ai = ai_status2(ai_verdict("UC2", ctx["category"], pr.get("cly_id")),
                    ai_verdict2("UC2", ctx["category"], pr.get("cly_id"))) if flag == "VERIFY" else ""
    if flag == "VERIFY" and not ai: ai = "unverified"   # flagged but no verdict yet → show 'unverified', never blank (would read as trusted)
    if ai == "verify-1judge": note = ("(1 of 2 AI judges confirmed — treat as tentative) " + note).strip()
    if ai == "artifact": note = ("⚠ AI: likely bad match / pack mixup — do not trust this gap. " + note).strip()
    # per-app PACK TEXT (from each app's own listing) — makes a "pack mismatch" VERIFIABLE, not just asserted
    packtext = {d["app"]: (d.get("size") or "") for d in pr.get("detail", [])}
    rows.append({**pr,
        "format": "multipack" if pr.get("is_multipack") else "single",   # explicit single vs pack-of-N (clarity)
        "measure": unit_for(ctx, pr["subcategory"])[2],   # ml (volume) or g (weight) — so sizes aren't bare numbers
        "blinkit": valid.get("blinkit", ""), "instamart": valid.get("instamart", ""), "zepto": valid.get("zepto", ""),
        "blinkit_pack": packtext.get("blinkit", ""), "instamart_pack": packtext.get("instamart", ""),
        "zepto_pack": packtext.get("zepto", ""),
        "cheapest_app": lo_p, "gap_rs": gap_rs, "gap_pct": gap_pct, "verdict": verdict,
        "out_of_stock_on": ",".join(oos), "flag": flag, "ai_check": ai,
        "note": note})

rows.sort(key=lambda r: -r["gap_pct"])
COLS = ["cly_id","pincode","city","snapshot_date","subcategory","brand","product",
        "format","measure","unit_size","pack_count","pack_size",
        "blinkit","instamart","zepto","blinkit_pack","instamart_pack","zepto_pack",
        "cheapest_app","gap_rs","gap_pct","verdict","out_of_stock_on","flag","ai_check","note"]
write_csv(ctx["catdir"], "UC2_PRICE_PARITY.csv", COLS, rows)

# big-gap evidence for AI-verify (belongs to UC2)
big = [r for r in rows if r["flag"] == "VERIFY"]
json.dump([{"product": r["product"], "gap_pct": r["gap_pct"], "detail": r["detail"]} for r in big],
          open(os.path.join(ctx["catdir"], "_biggap_verify.json"), "w"), indent=1)
print(f"[{ctx['category']}] UC2 parity: {len(rows)} products compared · {len(big)} big-gaps flagged → UC2_PRICE_PARITY.csv")

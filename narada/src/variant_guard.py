#!/usr/bin/env python3
"""
Narada · Formulation-tier guard (the precise "with malai / extra masala" solver).
A token in a title ("prebiotic", "alkaline") does NOT prove the sibling lacks it (titles are
partial) — a raw token guard over-splits (D-036). And MRP-disagreement is ambiguous: it can be
a real formulation tier (Pluckk plain ₹65 vs malai ₹99) OR just MRP inflation (Himalayan
₹960 vs ₹720, same product). The DISCRIMINATOR: does a real price TIER exist in the group?

This uses variant_scan's corroborated tiers: a match is a formulation mismatch ONLY when
  (a) its brand·size group has a scan-confirmed add-in tier (cheaper base + pricier add-in
      siblings BOTH stocked, add-in token explains the premium), AND
  (b) the matched pair straddles that tier (one ~base price + lacks token, other ~add-in price
      + has token).
→ catches Pluckk plain↔malai · leaves naming-noise (equal MRP) and inflation (no tier) alone.

Run: python3 narada/src/variant_guard.py   (dry report; add --report for csv)
"""
import json, os, csv, re
from collections import defaultdict
import subcategories as SC

ROOT = SC.ROOT
SCAN = os.path.join(ROOT, "narada-intel", "_variant", "formulation_candidates.csv")

# scan-confirmed add-in tiers: (subcat,brand,size) -> {token, base_hi, addin_lo}
tiers = {}
if os.path.exists(SCAN):
    for r in csv.DictReader(open(SCAN)):
        if r["mrp_moved"] != "YES": continue
        def hi(s): return max(int(x) for x in re.findall(r"\d+", s))
        def lo(s): return min(int(x) for x in re.findall(r"\d+", s))
        tiers.setdefault((r["subcat"], r["brand"], r["size"]), []).append(
            {"token": r["token"], "base_hi": hi(r["mrp_without"]), "addin_lo": lo(r["mrp_with"])})

def has_tok(name, tok): return tok in re.split(r"[^a-z0-9]+", (name or "").lower())

# a tier is REAL only if a SINGLE platform stocks BOTH a base SKU (no token, cheap) and an
# add-in SKU (token, pricier) — proving the retailer treats them as distinct products (not just
# a partial title on the other platform). This excludes the MRP-inflation false positive.
def real_tier(sub, brand, size, tok, base_hi, addin_lo, PLATPROD):
    for plat in ("blinkit", "instamart", "zepto"):
        prods = PLATPROD.get((sub, brand, size, plat), [])
        base = any(v and v <= base_hi and not has_tok(n, tok) for n, v in prods)
        addn = any(v and v >= addin_lo and has_tok(n, tok) for n, v in prods)
        if base and addn: return True
    return False

flagged = []
for sub in SC.CONFIG:
    mp = os.path.join(SC.out_dir(sub), "mapped.json"); vp = os.path.join(SC.out_dir(sub), "verified.csv")
    if not os.path.exists(mp): continue
    cert = {r["master_id"] for r in csv.DictReader(open(vp))} if os.path.exists(vp) else set()
    MRP = {}; PLATPROD = defaultdict(list)
    for plat in ("blinkit", "instamart", "zepto"):
        try:
            for r in json.load(open(os.path.join(SC.out_dir(sub), f"{plat}_clean.json"))):
                MRP[(plat, str(r["source_id"]))] = (r.get("mrp") or r.get("price"))
        except FileNotFoundError: pass
    # per-platform SKU list keyed by (sub,brand,size) from normalized.json
    try:
        for r in json.load(open(os.path.join(SC.out_dir(sub), "normalized.json"))):
            if r.get("norm_brand") and r.get("qty_ml_or_g"):
                key = (sub, r["norm_brand"], f"{r['qty_ml_or_g']}x{r.get('pack_count') or 1}", r["platform"])
                PLATPROD[key].append((r.get("norm_name"), r.get("mrp") or r.get("price")))
    except FileNotFoundError: pass
    for m in json.load(open(mp)):
        size = f"{m.get('qty_ml_or_g')}x{m.get('pack_count') or 1}"
        grp = [t for t in tiers.get((sub, m.get("brand"), size), [])
               if real_tier(sub, m.get("brand"), size, t["token"], t["base_hi"], t["addin_lo"], PLATPROD)]
        if not grp: continue
        members = [(p, e.get("name"), MRP.get((p, str(e["source_id"])))) for p, e in m["matches"].items()]
        for t in grp:
            base = [(p, n, v) for p, n, v in members if v and v <= t["base_hi"] and not has_tok(n, t["token"])]
            addin = [(p, n, v) for p, n, v in members if v and v >= t["addin_lo"] and has_tok(n, t["token"])]
            if base and addin:   # the match straddles a real tier → different formulation
                flagged.append((sub, m["master_id"], m["master_id"] in cert, t["token"],
                                f"base ₹{base[0][2]} ({base[0][0]}) vs +{t['token']} ₹{addin[0][2]} ({addin[0][0]})",
                                m.get("display_name", "")[:34]))
                break

print(f"formulation-tier guard: {len(flagged)} matches straddle a real add-in tier\n")
for sub, mid, iscert, tok, why, nm in flagged:
    print(f"   {'CERTIFIED⚠️' if iscert else 'held/ok  '} {mid} [{sub[:12]:12}] {nm:34} +{tok:8} {why}")
cert_hits = [f for f in flagged if f[2]]
print(f"\n → {len(cert_hits)} of these are currently CERTIFIED (would be held as formulation mismatches)")
print("   (0 = current certified set already clean; the guard is scale-robustness + explains the Pluckk hold)")

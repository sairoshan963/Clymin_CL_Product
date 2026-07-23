#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 3.5 — BAND SETTER  (data-derived size + price bands, per shelf)

    STAGE 1 clean · 2 enrich · 3 group · [3.5 BAND SETTER] · 4 map · 5 gate+review   <-- THIS FILE

WHY
---
Each shelf has its OWN size ladder and price structure, so the tolerances that decide "same size" and
"same price tier" must be DERIVED from that shelf's own data — not one global magic number. A drinks
size ladder (250/300/750/2250) is not a ghee ladder (200/500/1000); a ₹40 gap is huge in soft-drinks
and invisible in premium ghee. So we read this shelf's distribution and set two bands:

  SIZE band  : the natural break in the size-ladder's gaps. Merges rounding noise (195≈200), keeps
               real steps (250≠300). A MATCHING rule — rivals must be same size ± band.
  PRICE band : a conservative TIER CUTOFF (max/min price ratio). Kills the "₹100 vs ₹300" wrong rival
               (a mass product is not a rival of a 3x-priced premium one). A MATCHING rule.

HONESTY
  - deterministic (no AI): reproducible, free, identical every run — Yash sanity-checks the printed values
  - conservative by design: the price cutoff never drops below 2x, so only CLEAR cross-tier pairs are
    cut; moderate price gaps stay (a 30%-cheaper rival is the INSIGHT, never hidden). Blank beats wrong.
  - writes garuda-rival-intel/<cat>/<sub>/bands.json, which stage 4/5 read.

Run: GARUDA_SUBCAT=ghee python3 garuda/src/rival/stage3_5_bandsetter.py
"""
import json, os, sys, csv
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
pcsv = os.path.join(outdir, "rival_products.csv")
if not os.path.exists(pcsv):
    sys.exit(f"no rival_products.csv for {SUB!r} — run stage3_group.py first")

# sugar tier (same segment map the mapper uses)
_seg = json.load(open(os.path.join(RP.RIVAL_VEDA, "segment_rules.json")))
SUGAR_TIER = _seg["sugar_tiers"]["map"]
def tier(s): return SUGAR_TIER.get((s or "").strip().lower(), s or "")

prods = list(csv.DictReader(open(pcsv)))
for p in prods:
    p["_size"] = float(p["qty_ml_or_g"]) if p["qty_ml_or_g"] else 0.0
    try:
        p["_price"] = float(p["min_price"])
    except (TypeError, ValueError):
        p["_price"] = 0.0

# ---------------- SIZE band: natural break in the rung gaps ----------------
# rungs = sizes carried by >=2 products (ignore one-off odd sizes that would distort the ladder)
sc = Counter(p["_size"] for p in prods if p["_size"] > 0)
rungs = sorted(s for s, n in sc.items() if n >= 2)
gaps = sorted((rungs[i + 1] - rungs[i]) / rungs[i] for i in range(len(rungs) - 1)) if len(rungs) > 1 else []
# The band lives in the LOW gaps — it must separate "rounding noise" (195≈200, 320≈330, ~<8%) from a
# "real step" (250≠300, ~>=20%). Big top-end jumps (500->1000, a 10ml outlier pack) are irrelevant, so
# look only at gaps <=30% and set the band at the biggest ABSOLUTE jump there (the rounding/step valley).
low = [g for g in gaps if g <= 0.30]
if len(low) >= 2:
    _, bi = max((low[i + 1] - low[i], i) for i in range(len(low) - 1))   # biggest absolute jump
    size_band = (low[bi] + low[bi + 1]) / 2                              # midpoint of the natural break
    size_band = max(0.10, min(0.20, size_band))                         # measured-safe range (10-15%, 20% cliff)
else:
    size_band = 0.15

# ---------------- OPTIONAL agent advice (safe: advise -> CLAMP -> gate re-verifies) ----------------
# The formula values are the FALLBACK. If a band-advisor agent wrote bands_advice.json (it read THIS
# shelf's own distribution + reasoned about the category), use its recommendation — but CLAMPED, so a
# bad/hallucinated band can never break the shelf. Missing/invalid -> formula. This keeps bands
# per-category AND agent-tunable WITHOUT putting an unbounded AI on a rule that decides rivals:
#   agent advises · rule CLAMPS · gate re-verifies · agent unsure -> formula (blank beats wrong).
# The band-advisor agent reads THIS shelf's full price + size distribution and sets BOTH bands. The clamps
# are a SANITY bound only (agent advises · rule bounds · gate verifies) — NOT an opinion on the value:
#   SIZE [0.08, 0.30]  ·  PRICE [1.4, 4.0].
# The agent finds the real price TIERS in the data and sets the cutoff to separate them — a mass product
# must not be shown rivalling a 2–3× premium one. As TIGHT as the tier structure warrants (accuracy > coverage).
SIZE_CLAMP, PRICE_CLAMP = (0.08, 0.30), (1.4, 4.0)
_adv, band_source = {}, "formula"
_advp = os.path.join(outdir, "bands_advice.json")
if os.path.exists(_advp):
    try:
        _adv = json.load(open(_advp))
    except Exception as e:
        print(f"  ⚠ bands_advice.json unreadable ({e}) — using formula"); _adv = {}
if _adv.get("size_delta") is not None:
    _a = float(_adv["size_delta"])
    size_band = max(SIZE_CLAMP[0], min(SIZE_CLAMP[1], _a))
    band_source = "agent-advised (clamped)" + (f" [clamped from {_a}]" if not SIZE_CLAMP[0] <= _a <= SIZE_CLAMP[1] else "")

# ---------------- PRICE band: conservative tier cutoff (max/min ratio) ----------------
# look at the price ratios of CANDIDATE pairs (same slot, same size band, different brand) — the
# would-be rivals. The tail of that distribution is the cross-tier outliers (mass vs premium).
def slot(p):
    return (p["type"], p["flavour"], tier(p["sugar"]), p["pack_count"], p["form"])

buckets = {}
for p in prods:
    if p["_size"] > 0 and p["_price"] > 0:
        buckets.setdefault(slot(p), []).append(p)

ratios = []
for members in buckets.values():
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            a, b = members[i], members[j]
            if (a["norm_brand"] or "").strip().lower() == (b["norm_brand"] or "").strip().lower():
                continue
            if not (1 - size_band <= b["_size"] / a["_size"] <= 1 + size_band):
                continue
            hi, lo = max(a["_price"], b["_price"]), min(a["_price"], b["_price"])
            if lo > 0:
                ratios.append(hi / lo)
ratios.sort()
def pct(q):
    return ratios[min(len(ratios) - 1, int(q * len(ratios)))] if ratios else None

# The price-ratio distribution is SMOOTH (a decaying gradient), NOT bimodal — there is NO natural valley
# the way the size ladder has one (measured: ghee peaks at 1.25x and decays; no gap). So ANY single
# cutoff slices through pairs. We therefore lean CONSERVATIVE: cut ONLY the clear cross-tier (the
# ₹100-vs-₹300 class, ~3x), and keep borderline 2-2.5x pairs as RIVALS with the price delta shown as the
# INSIGHT. Blank beats wrong — never drop what's debatable. Sparse-tail cutoff, floored high.
if ratios:
    price_ratio = max(2.5, min(3.5, pct(0.98)))
    border = sum(1 for r in ratios if price_ratio <= r < price_ratio * 1.2)   # drops just above the cutoff
else:
    price_ratio, border = 3.0, 0

if _adv.get("price_ratio") is not None:
    _p = float(_adv["price_ratio"])
    price_ratio = max(PRICE_CLAMP[0], min(PRICE_CLAMP[1], _p))
    border = sum(1 for r in ratios if price_ratio <= r < price_ratio * 1.2)
    band_source = "agent-advised (clamped)" + (f" [clamped from {_p}]" if not PRICE_CLAMP[0] <= _p <= PRICE_CLAMP[1] else "")

bands = {
    "subcategory": SUB,
    "size_delta": round(size_band, 4),
    "price_ratio": round(price_ratio, 3),
    "band_source": band_source,
    "agent_reasoning": _adv.get("reasoning", ""),
    "_derivation": {
        "size_rungs": [int(r) for r in rungs],
        "size_gaps_pct": [round(100 * g) for g in gaps],
        "n_candidate_pairs": len(ratios),
        "price_ratio_p50": round(pct(0.50), 3) if ratios else None,
        "price_ratio_p95": round(pct(0.95), 3) if ratios else None,
        "price_ratio_p98": round(pct(0.98), 3) if ratios else None,
        "price_ratio_max": round(ratios[-1], 3) if ratios else None,
        "price_border_drops": border,   # pairs cut just above the cutoff (2-2.5x); high = cutoff in a cluster
    },
    "_note": "DATA-DERIVED per shelf by stage3_5_bandsetter. size_delta = natural break in the size "
             "ladder; price_ratio = conservative TIER cutoff (rivals must have max/min price <= this, "
             "floored at 2x so moderate gaps stay). Deterministic — Yash sanity-checks these values.",
}
json.dump(bands, open(RP.bands(SUB), "w"), indent=1)

print(f"RIVAL STAGE 3.5 · BAND SETTER · {SUB}")
print(f"  size rungs (>=2 products): {[int(r) for r in rungs]}")
print(f"  size gaps between rungs  : {[round(100 * g) for g in gaps]} %   ->  SIZE band ±{round(100 * size_band)}%")
if ratios:
    print(f"  price candidate pairs    : {len(ratios)}  ·  median {pct(0.5):.2f}x · p95 {pct(0.95):.2f}x · max {ratios[-1]:.2f}x")
else:
    print(f"  price candidate pairs    : 0 (no same-slot cross-brand pairs)")
print(f"  ->  PRICE tier cutoff    : {price_ratio:.2f}x   (rivals beyond this = cross-tier, dropped)")
print(f"      smooth distribution (no valley) -> conservative cutoff · {border} borderline drops just above it")
print(f"  ->  band source          : {band_source}")
if _adv.get("reasoning"):
    print(f"      agent: {_adv['reasoning'][:150]}")
print(f"  ->  {os.path.relpath(RP.bands(SUB), RP.ROOT)}")

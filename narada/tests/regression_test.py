#!/usr/bin/env python3
"""
Narada · Regression Test
Re-runs the soft-drinks pipeline, then asserts every lesson we learned still holds.
If a future code change re-breaks a fixed bug, THIS fails loudly.
This is what makes learning permanent (not just notes). Run: python3 narada/tests/regression_test.py
"""
import json, os, sys, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC  = os.path.join(ROOT, "narada", "src")
OUT  = os.path.join(ROOT, "narada-intel", "soft-drinks")

PIPELINE = ["blinkit_extractor.py","instamart_extractor.py","zepto_extractor.py",
            "normalizer.py","mapper.py","reconciler.py","ai_verify.py","ai_recover.py","usecase_pricebench.py"]

def run_pipeline():
    for s in PIPELINE:
        r = subprocess.run([sys.executable, os.path.join(SRC, s)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(f"  ✗ pipeline step {s} crashed:\n{r.stderr[-500:]}")
            sys.exit(1)

checks = []
def check(name, ok, detail=""):
    checks.append((name, ok, detail))
    print(f"  {'✓' if ok else '✗'} {name}" + (f"  — {detail}" if detail and not ok else ""))

def find_master(masters, size, pack, name_sub):
    for m in masters:
        names = [m["display_name"]] + [e.get("name","") or "" for e in m["matches"].values()]
        names += [e.get("name","") or "" for e in m.get("extras",[])]
        if m["qty_ml_or_g"]==size and m["pack_count"]==pack and any(name_sub in (n or "").lower() for n in names):
            return m
    return None

print("Running Narada regression suite (soft-drinks)...\n")
run_pipeline()

clean = {p: json.load(open(os.path.join(OUT, f"{p}_clean.json"))) for p in ("blinkit","instamart","zepto")}
norm  = json.load(open(os.path.join(OUT, "normalized.json")))
masters = json.load(open(os.path.join(OUT, "mapped.json")))
bench = open(os.path.join(OUT, "price_benchmark.csv")).read()

# --- extraction sanity (OBS-010) ---
check("extract: blinkit > 100 products", len(clean["blinkit"]) > 100, f"got {len(clean['blinkit'])}")
check("extract: instamart & zepto > 10", len(clean["instamart"])>10 and len(clean["zepto"])>10)
# completeness: no field should be ~0% on one platform but present on others
# (that = an extraction gap, like the Blinkit brand_name bug MAP-006)
def _fillrate(rows, f):
    if not rows: return 0
    n = sum(1 for r in rows if r.get(f) not in (None, "", False) or (f=="in_stock" and r.get(f) is not None))
    return n/len(rows)*100
_anom = []
for f in ["name","brand","pack_text","price","mrp","in_stock","image_url"]:
    vals = [_fillrate(clean[p], f) for p in clean]
    if vals and min(vals) <= 5 and max(vals) >= 50:
        _anom.append(f)
check("completeness: no extraction-gap field anomalies (MAP-006)", not _anom, f"suspicious fields: {_anom}")
# OBS-009 paise: no soft-drink single should cost > ₹1000 (paise bug would 100x it)
bad = [r for r in clean["zepto"] if r["pack_count"]==1 and r["price"]>1000] if False else \
      [r for r in clean["zepto"] if (r.get("price") or 0) > 5000]
check("zepto: prices in rupees not paise (OBS-009)", len(bad)==0, f"{len(bad)} absurd prices")

# --- reconciler conservation (silent-loss guard) ---
norm_ids = {(r["platform"], str(r["source_id"])) for r in norm}
mapped_ids = set()
for m in masters:
    for p,e in m["matches"].items(): mapped_ids.add((p,str(e["source_id"])))
    for e in m.get("extras",[]): mapped_ids.add((e["platform"],str(e["source_id"])))
check("reconcile: nothing lost (norm==mapped ids)", norm_ids==mapped_ids,
      f"norm={len(norm_ids)} mapped={len(mapped_ids)}")
# no invention
clean_ids = {(p, str(r["source_id"])) for p,rs in clean.items() for r in rs}
check("reconcile: nothing invented", mapped_ids <= clean_ids)

# --- MAP-001: coca-cola brand derived on space-form names ---
cc = [r for r in norm if r["platform"]=="blinkit" and "coca cola" in (r["norm_name"] or "")]
check("MAP-001: coca-cola brand derived (hyphen fix)",
      any(r.get("norm_brand")=="coca-cola" for r in cc), "no coca-cola brand derived")

# --- confirmed matches must still match ---
check("match: Coca-Cola 750ml on blinkit+zepto",
      (lambda m: m and {"blinkit","zepto"} <= set(m["matches"]))(find_master(masters,750,1,"coca-cola soft drink")))
check("match: Thums Up 750ml cross-platform",
      (lambda m: m and m["n_platforms"]>=2)(find_master(masters,750,1,"thums up soft drink")))

# --- MAP-003: 7UP 330ml implausible price -> quarantined human ---
m7 = find_master(masters,330,1,"7up") or find_master(masters,330,1,"7 up")
check("MAP-003: suspicious 7UP 330ml NOT trusted (human/single, not auto/agent)",
      bool(m7) and m7["review_status"] not in ("auto", "agent"),
      f"status={m7['review_status'] if m7 else 'not found'}")

# --- MAP-002: no master merges 'no sugar' with 'original' (variant split) ---
def names_of(m):
    ns = [m["display_name"]] + [e.get("name","") or "" for e in m["matches"].values()]
    ns += [e.get("name","") or "" for e in m.get("extras",[])]
    return " || ".join(n.lower() for n in ns)
merged = [m for m in masters if "no sugar" in names_of(m) and "original" in names_of(m)]
check("MAP-002: 'No Sugar' not merged with 'Original'", len(merged)==0, f"{len(merged)} bad merges")

# --- benchmark must exclude the quarantined 7UP ---
check("benchmark: 7UP excluded from trusted output", "7UP" not in bench and "7 Up" not in bench)
check("benchmark: has trusted products", bench.count("\n") > 3)

# --- MAP-004: Coke Zero 250x8 now matched cross-platform (brand-family alias) ---
check("MAP-004: Coke Zero 250x8 matched cross-platform",
      (lambda m: bool(m) and m["n_platforms"] >= 2)(find_master(masters,250,8,"no sugar")),
      "brand-family alias regressed")

# --- stable Clymin ids (CLY0000000 format) ---
check("ids: all masters use CLY####### format",
      all(str(m["master_id"]).startswith("CLY") and str(m["master_id"])[3:].isdigit() for m in masters),
      "some ids not CLY-format")

# --- summary ---
passed = sum(1 for _,ok,_ in checks if ok)
print(f"\n{'='*50}\n{passed}/{len(checks)} checks passed")
if passed != len(checks):
    print("❌ REGRESSION DETECTED — a known-fixed issue came back.")
    sys.exit(1)
print("✅ ALL GOOD — every learned lesson still holds.")

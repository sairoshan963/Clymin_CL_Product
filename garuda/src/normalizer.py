#!/usr/bin/env python3
"""
Garuda · Normalizer (Prototype 4)
Merges the 3 clean platform lists and adds NORMALIZED fields so the mapper can
match fairly: norm_name, norm_brand, qty (base ml/g), pack_count, dedupe_key.
Only cleans/standardizes — does NOT match across platforms. Provided data only.
"""
import json, os, csv, re

import subcategories as SC
ROOT = SC.ROOT
TARGET, _C = SC.cfg()
OUT_DIR = SC.out_dir(TARGET)

import veda
BRAND_ALIAS = veda.brand_aliases()   # loaded from garuda-veda (single source), NOT hardcoded

# --- ID-card vocab (loaded from veda, NOT hardcoded) — for flavour / add-in / sugar / format ---
# The PURPOSE of normalization is to break each product into ALL its pieces (the full ID card),
# so every piece is visible + verifiable in the file — not hidden inside the matcher.
_VC = veda.variant_config()
_FLAVOURS  = set(_VC.get("flavours", []))
_FLAV_SYN  = _VC.get("flavour_synonyms", {})
_ZERO_TOK  = set(_VC.get("zerosugar_tokens", []))
_ZERO_PHR  = _VC.get("zerosugar_phrases", [])
_DIET_TOK  = set(_VC.get("diet_tokens", []))
_LIGHT_TOK = set(_VC.get("light_tokens", []))
try:
    _AX = json.load(open(os.path.join(ROOT, "garuda-veda", "data", "formulation-axis.json")))["axes"]
    _ADDINS = set(sum(_AX.values(), []))          # malai, masala, probiotic, organic, ...
except Exception:
    _ADDINS = set()
_FORMS = _VC.get("forms", ["glass bottle", "tetra", "pouch", "sachet", "powder", "can", "bottle", "pet"])

def _toks(s):
    return set(t for t in re.split(r"[^a-z0-9]+", (s or "").lower()) if t)

def id_flavour(name):
    toks = _toks(name)
    fl = {f for f in _FLAVOURS if f in toks} | {_FLAV_SYN[t] for t in toks if t in _FLAV_SYN}
    return "+".join(sorted(fl)) if fl else ""

def id_addin(name):
    return "+".join(sorted(t for t in _ADDINS if t in _toks(name)))

def id_sugar(name):
    low = (name or "").lower(); toks = _toks(name)
    if (toks & _ZERO_TOK) or any(p in low for p in _ZERO_PHR): return "zero"
    if toks & _DIET_TOK:  return "diet"
    if toks & _LIGHT_TOK: return "light"
    return "regular"

def id_form(name):
    low = (name or "").lower()
    for f in _FORMS:
        if f in low: return "glass" if f == "glass bottle" else f
    return ""

def norm_name(name):
    if not name: return ""
    n = name.split("|")[0]                    # drop marketing suffix after "|"
    n = n.lower()
    n = re.sub(r"[^a-z0-9\s]", " ", n)         # strip punctuation
    n = re.sub(r"\s+", " ", n).strip()
    return n

def norm_brand(brand):
    if not brand: return None
    b = re.sub(r"\s+", " ", brand.lower().strip())
    return BRAND_ALIAS.get(b, b)

# --- Config-driven FMCG unit map (garuda-veda/units.json): unit -> (family, base_unit, mult).
# Families: weight(g) · volume(ml) · count(piece) · length(m). New units = one config line.
# Unknown units are FLAGGED in _UNKNOWN_UNITS (never silently defaulted). ---
_UNITS_CFG = json.load(open(os.path.join(ROOT, "garuda-veda", "units.json")))["units"]
UNIT_MAP = {u.lower(): tuple(v) for u, v in _UNITS_CFG.items()}     # unit -> (family, base, mult)
_UNIT_ALT = "|".join(sorted((re.escape(u) for u in UNIT_MAP), key=len, reverse=True))  # longest-first
_SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(" + _UNIT_ALT + r")\b", re.I)
_ANYUNIT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([a-zA-Z]{1,10})\b")   # to detect UNKNOWN units
_NON_UNIT = {"x", "pack", "packs", "combo", "box", "jar", "bottle", "pet", "tin", "can", "carton",
             "pouch", "tetra", "tpk", "of", "off", "rs", "mrp", "free", "value", "save", "new",
             "days", "day", "month", "months", "year", "hrs", "hr", "kcal", "cal", "star"}
_UNKNOWN_UNITS = {}   # unit -> [sample product names]  (surfaced at end of run; NOT defaulted)

def parse_qty(pack_text, name="", net_weight_g=None):
    """Return (qty_value_base, base_unit, qty_ml_or_g, pack_count, family)."""
    t = (pack_text or "").lower()
    paren = re.search(r"\(([^)]+)\)", t)       # Zepto "1 pc (750 ml)" -> use inside the parens
    inner = paren.group(1) if paren else t
    if not re.search(r"\d", inner) and name:
        inner = name.lower()

    # pack count (multipack): "8 x 250", "750 ml x 4", "pack of 6"
    count = 1
    m = re.search(r"(\d+)\s*x\s*\d", inner)
    if m: count = int(m.group(1))
    else:
        m = re.search(r"x\s*(\d+)", inner)
        if m: count = int(m.group(1))
        else:
            m = re.search(r"pack of\s*(\d+)", inner)
            if m: count = int(m.group(1))

    sizes = _SIZE_RE.findall(inner) or (_SIZE_RE.findall(name.lower()) if name else [])

    # 1) WEIGHT / VOLUME / LENGTH size wins (a per-item measurable quantity)
    meas = [(v, u) for v, u in sizes if UNIT_MAP[u.lower()][0] != "count"]
    if meas:
        val, unit = meas[0]
        fam, base, mult = UNIT_MAP[unit.lower()]
        bv = round(float(val) * mult)
        return (bv, base, bv, count, fam)

    # 2) FALLBACK: net_weight_g (candies/combos carry size there; field's unit is grams)
    if net_weight_g not in (None, "", 0, "0"):
        try:
            nwg = round(float(net_weight_g))
            if nwg > 0:
                return (nwg, "g", nwg, count, "weight")
        except (TypeError, ValueError):
            pass

    # 3) COUNT family: "50 pcs", "14 tabs", "1 dozen" — the quantity IS a count (no ml/g)
    cnt = [(v, u) for v, u in sizes if UNIT_MAP[u.lower()][0] == "count"]
    if cnt:
        val, unit = cnt[0]
        fam, base, mult = UNIT_MAP[unit.lower()]     # count/piece; dozen -> x12
        n = round(float(val) * mult)
        if n > 0:
            return (n, base, n, count, fam)

    # 4) UNKNOWN unit in the pack text? FLAG it (surfaced at run end) — never default to ml
    for v, w in _ANYUNIT_RE.findall(inner):
        w = w.lower()
        if w not in UNIT_MAP and w not in _NON_UNIT:
            _UNKNOWN_UNITS.setdefault(w, [])
            if name and len(_UNKNOWN_UNITS[w]) < 3:
                _UNKNOWN_UNITS[w].append(name[:50])
    return (None, None, None, count, None)

# --- load the 3 clean lists ---
records = []
for p in ("blinkit", "instamart", "zepto"):
    fp = os.path.join(OUT_DIR, f"{p}_clean.json")
    if os.path.exists(fp):
        records.extend(json.load(open(fp)))

# --- pass 1: normalize ---
seen = set()
out = []
for r in records:
    key = f"{r['platform']}:{r['source_id']}"
    if key in seen:
        continue
    seen.add(key)
    nn = norm_name(r.get("name"))
    qv, qu, qmg, pc, fam = parse_qty(r.get("pack_text"), r.get("name") or "", r.get("net_weight_g"))
    r = dict(r)
    r["norm_name"] = nn
    r["norm_brand"] = norm_brand(r.get("brand"))
    r["qty_value"] = qv
    r["qty_unit"] = qu
    r["qty_ml_or_g"] = qmg
    r["qty_family"] = fam                 # weight | volume | count | length | None
    r["pack_count"] = pc
    r["is_multipack"] = pc > 1
    # --- the FULL ID card (the real purpose of normalization) ---
    r["flavour"] = id_flavour(r.get("name")) or "regular"   # cola / lemon / mango ...
    r["add_in"]  = id_addin(r.get("name"))                   # malai / masala / probiotic ...
    r["sugar"]   = id_sugar(r.get("name"))                   # zero / diet / light / regular
    r["form"]    = id_form(r.get("name"))                    # can / bottle / tetra / powder ...
    # --- #5 PROVENANCE: where each key piece came from (auditable/trustable) ---
    r["prov_brand"] = "field" if r.get("brand") else ("derived" if r["norm_brand"] else "missing")
    r["prov_size"]  = "structured" if (r.get("pack_text") and re.search(r"\d", r.get("pack_text") or "")) else ("name" if qmg else "missing")
    # --- #2 CONFIDENCE: how sure are we of this card? (flag the weak ones) ---
    flags = []
    if not qmg: flags.append("no-size")
    if not r["norm_brand"]: flags.append("no-brand")
    r["card_flags"] = flags
    r["card_confidence"] = "low" if flags else "high"
    r["dedupe_key"] = key
    out.append(r)

# --- pass 2: derive missing brand from in-data brand vocabulary (e.g. Blinkit) ---
vocab = sorted({r["norm_brand"] for r in out if r["norm_brand"]}, key=len, reverse=True)
derived = 0
for r in out:
    if not r["norm_brand"] and r["norm_name"]:
        for b in vocab:
            # match hyphen-insensitively: norm_name has punctuation stripped ("coca cola"),
            # but vocab brand may be hyphenated ("coca-cola")
            if b and b.replace("-", " ") in r["norm_name"]:
                r["norm_brand"] = b
                r["prov_brand"] = "derived"
                derived += 1
                break

# --- #3 SINGLE-PRODUCT-BRAND flag: self-learning needs 2+ products to spot differences.
# a brand with only ONE product can't self-learn its variants → mark it (fall back to Claude/held). ---
from collections import Counter as _C
_bcount = _C(r["norm_brand"] for r in out if r["norm_brand"])
for r in out:
    b = r["norm_brand"]
    r["single_product_brand"] = bool(b and _bcount[b] == 1)
    if r["single_product_brand"] and r["card_confidence"] == "high":
        r["card_confidence"] = "medium"     # can't cross-check its variants → a notch lower
        r["card_flags"] = r["card_flags"] + ["single-product-brand"]

# --- BRAND HIERARCHY: stamp COMPANY + SUB_BRAND from the brand registry (garuda-veda) ---
# The registry is a per-BRAND fact learned ONCE (AI) and cached — normalization only LOOKS IT UP.
#   company   = the owning parent (sunfeast -> ITC). Blank when genuinely unknown (small/local brands).
#   sub_brand = the product LINE, matched from the brand's known lines against this product's name
#               (sunfeast + "Dark Fantasy Choco Fills" -> "Dark Fantasy"). Blank is normal.
# Additive metadata only — must never change matching.
_REG_PATH = os.path.join(ROOT, "garuda-veda", "brand_registry.json")
_REG = json.load(open(_REG_PATH)) if os.path.exists(_REG_PATH) else {}
# CANONICAL BRAND (additive, 2026-07-24): the engine's norm_brand splits ONE brand into inconsistent
# strings ('nestle kitkat'/'kitkat'/'kit-kat' → all KitKat; degenerate 'nestle' loses the brand). The
# AI-clustered map collapses them to one canonical brand WITHOUT merging different brands (5 Star ≠ Fuse),
# so nothing downstream sees a product rival itself. norm_brand is LEFT UNTOUCHED, so the matcher's
# existing grouping cannot regress; canonical_brand is a NEW field both engines can adopt.
_CANON_PATH = os.path.join(ROOT, "garuda-veda", "brand_canonical.json")
_CANON = (json.load(open(_CANON_PATH)).get("map", {})) if os.path.exists(_CANON_PATH) else {}
def _canonical_brand(nb, company, name):
    co = (company or "").strip().lower()
    v = _CANON.get(f"{co}||{(nb or '').strip().lower()}")
    if v and v.strip().lower() != co:
        return v                                              # a real brand from the map
    if co:                                                    # degenerate/unmapped → recover the brand from the NAME
        n = " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (name or "").lower())) + " "
        nj = n.replace(" ", "")
        for bs, canon in sorted(((k.split("||", 1)[1], val) for k, val in _CANON.items() if k.startswith(co + "||")), key=lambda x: -len(x[0])):
            if canon.strip().lower() != co and ((" " + bs + " ") in n or bs.replace(" ", "") in nj):
                return canon
    return v or (nb or None)
_n_co = _n_sb = 0
for r in out:
    b = (r.get("norm_brand") or "").strip().lower()
    ent = _REG.get(b) or {}
    r["company"] = ent.get("company", "") or ""
    r["canonical_brand"] = _canonical_brand(b, r["company"], r.get("name"))
    if r["company"]:
        _n_co += 1
    sb = ""
    name_l = (r.get("name") or "").lower()
    # longest matching sub-brand wins ("Kool Cafe" before "Kool")
    for cand in sorted(ent.get("sub_brands", []), key=len, reverse=True):
        if cand and cand.lower() in name_l:
            sb = cand
            break
    r["sub_brand"] = sb
    if sb:
        _n_sb += 1
print(f"brand hierarchy: company filled {_n_co}/{len(out)} · sub_brand filled {_n_sb}/{len(out)} "
      f"(registry brands: {len(_REG)})")

# card_flags list → clean string for output
for r in out:
    r["card_flags"] = "|".join(r.get("card_flags") or [])

# --- write ---
json_path = os.path.join(OUT_DIR, "normalized.json")
json.dump(out, open(json_path, "w"), indent=2, ensure_ascii=False)

csv_path = os.path.join(OUT_DIR, "normalized.csv")
cols = ["platform","source_id","name","norm_name","brand","norm_brand",
        "company","sub_brand","canonical_brand",                 # ← brand hierarchy (from veda registry) + canonical brand
        "qty_ml_or_g","qty_unit","pack_count","is_multipack",
        "flavour","add_in","sugar","form",                       # ← the full ID card
        "card_confidence","card_flags","single_product_brand",   # ← #2/#3 confidence
        "prov_brand","prov_size",                                # ← #5 provenance
        "net_weight_g","manufacturer","pack_text",
        "price","mrp","in_stock","dedupe_key"]
with open(csv_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in out: w.writerow(r)

# --- summary ---
from collections import Counter
byplat = Counter(r["platform"] for r in out)
noqty = sum(1 for r in out if r["qty_ml_or_g"] is None)
nobrand = sum(1 for r in out if not r["norm_brand"])
multi = sum(1 for r in out if r["is_multipack"])
print("="*66)
print("GARUDA · Normalizer")
print("="*66)
print(f"total normalized products : {len(out)}   {dict(byplat)}")
print(f"brand derived from name   : {derived}   | still missing brand: {nobrand}")
print(f"missing qty (unparsed)    : {noqty}")
print(f"multipacks                : {multi}")
_fam = Counter(r.get("qty_family") or "none" for r in out)
print(f"quantity families         : {dict(_fam)}   (weight=g · volume=ml · count=piece · length=m)")
if _UNKNOWN_UNITS:
    # SMOKE ALARM: a unit we've never seen appeared — add it to garuda-veda/units.json (don't guess).
    print("\n⚠  UNKNOWN UNITS seen (NOT defaulted — add to garuda-veda/units.json):")
    for u, samples in sorted(_UNKNOWN_UNITS.items(), key=lambda kv: -len(kv[1])):
        print(f"     '{u}'  e.g. {samples}")
    try:
        json.dump(_UNKNOWN_UNITS, open(os.path.join(OUT_DIR, "_unknown_units.json"), "w"), indent=1, ensure_ascii=False)
    except Exception:
        pass
conf = Counter(r["card_confidence"] for r in out)
sp = sum(1 for r in out if r.get("single_product_brand"))
print(f"card confidence           : {dict(conf)}   (low = flagged/held)")
print(f"single-product brands     : {sp}   (self-learning can't cross-check these)")
print(f"\nwrote: {os.path.relpath(json_path, ROOT)}")
print(f"wrote: {os.path.relpath(csv_path, ROOT)}")
print("\n--- 12 sample ID cards (the full pieces) ---")
print(f"  {'brand':<11}{'size':>7} {'pk':>2} {'sugar':<7}{'flavour':<10}{'add-in':<9}{'form':<7}")
for r in out[:12]:
    print(f"  {(r['norm_brand'] or '-')[:10]:<11}{str(r['qty_ml_or_g']):>4}{(r['qty_unit'] or ''):<3}x{r['pack_count']:<2}"
          f"{r['sugar'][:6]:<7}{(r['flavour'] or '-')[:9]:<10}{(r['add_in'] or '-')[:8]:<9}{(r['form'] or '-')[:6]:<7}")

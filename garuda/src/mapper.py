#!/usr/bin/env python3
"""
Garuda · Mapper (Prototype 5) — the brain.
Matches the SAME product across Blinkit / Instamart / Zepto into master products.
Rule (conventions §4): same qty_ml_or_g + same pack_count + same variant flags,
brand match (or high name similarity if a brand is missing). Blocking keeps it fair.
Accuracy-first: ambiguous matches are flagged, never force-guessed. Provided data only.
"""
import json, os, csv, re
from difflib import SequenceMatcher
from collections import defaultdict, Counter

import subcategories as SC
ROOT = SC.ROOT
TARGET, _C = SC.cfg()
OUT_DIR = SC.out_dir(TARGET)

# Persistent master catalog: assigns a stable Clymin id (CLY0000001) per real
# product the FIRST time it's seen, then reuses it forever. Shared across all
# subcategories/runs so ids are globally unique & stable. (identity key = lookup)
CATALOG_PATH = os.path.join(ROOT, "garuda-intel", "master_catalog.json")
_catalog = json.load(open(CATALOG_PATH)) if os.path.exists(CATALOG_PATH) else {"next": 1, "map": {}}
def get_id(identity_key):
    if identity_key in _catalog["map"]:
        return _catalog["map"][identity_key]
    cid = f"CLY{_catalog['next']:07d}"
    _catalog["map"][identity_key] = cid
    _catalog["next"] += 1
    return cid

# variant/flavour tokens that MUST match (so "coke" != "coke zero", "lemon" != "mango").
# Zero-sugar synonyms (zero / no sugar / zero sugar / sugar free) unify into ONE flag
# "zerosugar" so "No Sugar" matches "Zero Sugar" but NOT "Original/regular". (MAP-002)
# All variant/matching knowledge is LOADED FROM garuda-veda (single source),
# NOT hardcoded here. When veda learns, this auto-updates next run.
import veda
_VCFG = veda.variant_config()
FLAVOURS = tuple(_VCFG["flavours"])
_FLAV_SYN = _VCFG.get("flavour_synonyms", {})   # e.g. lychee->litchi (unify, don't split)
PRICE_DISAGREE_RATIO = _VCFG["price_disagree_ratio"]
_ZERO_TOKENS  = set(_VCFG["zerosugar_tokens"])
_ZERO_PHRASES = _VCFG["zerosugar_phrases"]
_DIET_TOKENS  = set(_VCFG["diet_tokens"])
_LIGHT_TOKENS = set(_VCFG["light_tokens"])

# FORMULATION tiers (D-039): "same base + add-in" (with malai / +masala / +probiotic) is a
# different product. We split ONLY on tiers variant_scan CONFIRMED (real MRP premium + one
# platform stocks both base & add-in) — never a blind token list (that over-splits, D-036).
_TIERS = []
try:
    _TIERS = json.load(open(os.path.join(OUT_DIR, "confirmed_tiers.json")))
except Exception:
    pass

def _formulation_split(a, b):
    """True if a & b straddle a confirmed add-in tier (one is the base, the other the add-in)."""
    for t in _TIERS:
        if a["qty_ml_or_g"] != t["qty"] or a.get("pack_count") != t["pack"]: continue
        if a.get("norm_brand") != t["brand"] or b.get("norm_brand") != t["brand"]: continue
        tok = t["token"]
        ha = tok in (a.get("norm_name") or "").split(); hb = tok in (b.get("norm_name") or "").split()
        if ha != hb:   # one has the add-in word, the other doesn't → different formulation
            return True
    return False

def variant_flags(name):
    n = (name or "")
    toks = set(n.split())
    vf = set()
    if (toks & _ZERO_TOKENS) or any(p in n for p in _ZERO_PHRASES):
        vf.add("zerosugar")
    if toks & _DIET_TOKENS:  vf.add("diet")
    if toks & _LIGHT_TOKENS: vf.add("light")
    for v in FLAVOURS:
        if v in toks: vf.add(v)
    for t in toks:                              # synonyms -> canonical flavour
        if t in _FLAV_SYN: vf.add(_FLAV_SYN[t])
    return frozenset(vf)

def sugar_flags(name):
    """SUGAR axis — STRICT (Coke Zero ≠ Coke regular). Blank = regular."""
    n = (name or ""); toks = set(n.split())
    vf = set()
    if (toks & _ZERO_TOKENS) or any(p in n for p in _ZERO_PHRASES): vf.add("zerosugar")
    if toks & _DIET_TOKENS:  vf.add("diet")
    if toks & _LIGHT_TOKENS: vf.add("light")
    return frozenset(vf)

def flavour_flags(name):
    """FLAVOUR axis — a BLANK means 'flavour just omitted from the name', NOT a conflict."""
    toks = set((name or "").split())
    vf = {v for v in FLAVOURS if v in toks}
    vf |= {_FLAV_SYN[t] for t in toks if t in _FLAV_SYN}
    return frozenset(vf)


def _flav_full(x):
    """Flavour from norm_name PLUS the already-extracted `flavour` field. The `flavour` field is read
    from the FULL name at normalize-time, so it catches flavours hidden in a '|' marketing tail
    (e.g. 'Popcorn | Butter Lover's') that norm_name strips. Used ONLY in the HELD decision — never in
    same_product (merging), so the matched count is unaffected. (Lesson: Zepto hides flavour in tails.)"""
    ff = set(flavour_flags(x.get("norm_name")))
    fld = (x.get("flavour") or "").strip().lower()
    if fld and fld != "regular":
        ff |= set(t for t in re.split(r"[+/,\s]+", fld) if t)
    return frozenset(ff)

def _name_sim(x, y):
    """Name similarity that IGNORES word order (apps reword titles: 'X by Sunfeast'
    == 'Sunfeast X'). Take the MAX of order-sensitive ratio and bag-of-words overlap
    (Jaccard). General — no per-product rule. Only a CONFIRMER; the 4 gates already
    decided same-ness, so a high word-overlap here is safe, not a new merge."""
    seq = SequenceMatcher(None, x or "", y or "").ratio()
    tx = set(re.findall(r"[a-z0-9]+", (x or "").lower()))
    ty = set(re.findall(r"[a-z0-9]+", (y or "").lower()))
    jac = len(tx & ty) / len(tx | ty) if (tx or ty) else 0.0
    return max(seq, jac)

IMG_THR = float(os.environ.get("GARUDA_IMG_THR", "0.80"))    # photo-evidence bar (stage 3 nomination)
NAME_THR = float(os.environ.get("GARUDA_NAME_THR", "0.85"))  # text-evidence bar (names near-identical)
# sub-brand gate (brand-hierarchy): same brand + DIFFERENT product line = different product.
# MEASURED A/B (2026-07-21, all 47 subcats): 812 -> 812 matched (no gain); of the 2 products it changed,
# 1 was a REGRESSION — "Monster Zero Sugar Ultra" (blinkit) vs "Monster Energy Ultra Zero Sugar"
# (instamart/zepto) are the SAME product, but word-order made sub_brand extract differently
# ("Monster Zero Sugar" vs "Monster Energy") → the gate wrongly split a correct 3-app match.
# ROOT CAUSE: sub_brand is string-matched off the product NAME, so it is word-order sensitive and
# not stable across platforms — not reliable enough to gate matching on. DEFAULT OFF.
# (sub_brand remains a useful FIELD for rival mapping/display; enable with GARUDA_SUBBRAND_GATE=1 to retest.)
SUBBRAND_GATE = os.environ.get("GARUDA_SUBBRAND_GATE", "0") != "0"


def _physical_variant_ok(a, b):
    """The OBJECTIVE + VARIANT gates image is BLIND to and must never override: quantity family, size,
    pack-count, sugar, flavour, distinctive-token, formulation. Returns True iff a & b agree on ALL of them.
    (Extracted verbatim from same_product so both the text rule and the image-bridge share one gate set.)"""
    # SUB-BRAND gate (brand-hierarchy, from the veda registry): two products of the SAME brand but
    # DIFFERENT product LINES are different products (Sunfeast Dark Fantasy ≠ Sunfeast Mom's Magic).
    # Only fires when BOTH sides carry a sub_brand — a blank is "not stated", never a conflict.
    if SUBBRAND_GATE:
        sa, sb = (a.get("sub_brand") or "").strip().lower(), (b.get("sub_brand") or "").strip().lower()
        if sa and sb and sa != sb:           return False   # different product line → different product
    fa, fb = a.get("qty_family"), b.get("qty_family")
    if fa and fb and fa != fb:               return False   # different quantity family (count ≠ weight ≠ volume)
    if a["qty_ml_or_g"] != b["qty_ml_or_g"]: return False
    if a["pack_count"] != b["pack_count"]:   return False
    # SUGAR axis: strict — zero/diet ≠ regular (Coke Zero is NOT Coke)
    if sugar_flags(a["norm_name"]) != sugar_flags(b["norm_name"]): return False
    # FLAVOUR axis: split ONLY on a real CONFLICT — both name a flavour AND they differ.
    fa, fb = flavour_flags(a["norm_name"]), flavour_flags(b["norm_name"])
    if fa and fb and fa != fb: return False             # both named a flavour & differ → conflict → split
    # one side BLANK: safe only if the brand is SINGLE-flavour (a MULTI-flavour brand → ambiguous → hold).
    if bool(fa) != bool(fb):
        if a.get("norm_brand") and len(brand_flavours.get(a["norm_brand"], ())) > 1:
            return False
    # DATA-DRIVEN distinctive-token gate (stops over-grouped blobs at the SOURCE; D-036).
    da, db = _distinctive(a), _distinctive(b)
    ua, ub = _uniq_tokens(da, db), _uniq_tokens(db, da)  # tokens with NO fuzzy match on the other side
    if ua and ub:
        return False                                    # each side has a genuinely different variant word → split
    if bool(da) != bool(db):                            # one specific, one blank
        br = a.get("norm_brand") or b.get("norm_brand")
        if br and _brand_multivariant.get(br):           # brand has CONTRASTING variants → blank is ambiguous
            return False
    if _formulation_split(a, b): return False           # add-in tier (with malai / +masala) — D-039
    return True


def same_product(a, b):
    """Return (is_match, confidence). Only compares across different platforms. TEXT rule — UNCHANGED."""
    if not _physical_variant_ok(a, b): return (False, 0)
    ba, bb = a.get("norm_brand"), b.get("norm_brand")
    sim = _name_sim(a["norm_name"], b["norm_name"])
    if ba and bb:
        if ba != bb: return (False, 0)          # brands present but differ -> not same (image can BRIDGE this)
        if sim >= 0.80: return (True, 0.95)
        if sim >= 0.55: return (True, 0.85)
        return (True, 0.75)                     # same brand+size+pack+variant, weak name
    else:
        if sim >= 0.75: return (True, 0.80)     # brand missing -> lean on name
        return (False, 0)


def image_bridge(a, b, sim):
    """NOMINATE a pair for the 2 judges (never an auto-merge). Fires only when the TEXT rule rejected the
    pair for ONE reason: the BRAND-STRINGS differ ('Yippee' vs 'Sunfeast Yippee'). ALL physical/variant
    gates stay mandatory, so image can never bridge a size/flavour gap.

    THREE independent tickets — image is ONE witness, never the gatekeeper. (Before, image was the only
    ticket, so a low photo score could VETO pairs the text already proved: 'real activ orange juice' vs
    'real activ orange juice' was dropped at sim 0.78 purely because the apps used different pack-shots.)
       (a) photos match            sim >= IMG_THR
       (b) one brand CONTAINS the other   ('real activ' ⊃ 'real', 'alt co' ≈ 'alt co.')
       (c) product names near-identical   (name similarity >= NAME_THR)
    Whichever ticket gets it in, the 2 judges still make the final call."""
    if not _physical_variant_ok(a, b): return False
    ba, bb = a.get("norm_brand"), b.get("norm_brand")
    if not (ba and bb and ba != bb): return False        # brand must be the ONLY disagreement
    s = sim if sim is not None else 0.0
    if s >= IMG_THR: return True                          # (a) image evidence
    if (ba in bb) or (bb in ba): return True              # (b) brand evidence
    if _name_sim(a["norm_name"], b["norm_name"]) >= NAME_THR: return True   # (c) text evidence
    return False


def _plausible_unverified(a, b, sim):
    """A cross-app pair we did NOT send to a judge but which is still PLAUSIBLE — meaning it could
    genuinely be the SAME product, so neither side may be claimed 'single' until checked.

    CRUCIAL: a plausible COUNTERPART must share a COMPATIBLE brand. Two DIFFERENT-brand products that
    merely look alike (Amul ghee vs Nandini ghee — both ghee in similar jars, so high image) are NOT
    counterparts: "Amul is single" is in no way contradicted by "Nandini exists elsewhere". Only a
    same/contained-brand look-alike is evidence against 'single'. (Different brand + look-alike →
    they are simply two different products; each can still be a legitimate single.)"""
    ba, bb = a.get("norm_brand"), b.get("norm_brand")
    brand_compatible = bool(ba and bb and (ba == bb or ba in bb or bb in ba)) or not (ba and bb)
    if not brand_compatible:
        return False                           # different brands → not a counterpart → does NOT block 'single'
    s = sim if sim is not None else 0.0
    if _physical_variant_ok(a, b):
        return s >= 0.60                       # same brand-family + size/flavour/pack, photos not unrelated
    # blocked by a VARIANT gate — but was it a REAL conflict or just an AMBIGUOUS blank?
    # use the FULL flavour (norm_name + the captured `flavour` field) so a flavour hidden in a
    # stripped '|' tail (Cheese vs Butter Lover's) reads as a REAL conflict → different → single,
    # not a false "blank vs flavour" ambiguity → held.
    fa, fb = _flav_full(a), _flav_full(b)
    da, db = _distinctive(a), _distinctive(b)
    conflict = (fa and fb and fa != fb) or (_uniq_tokens(da, db) and _uniq_tokens(db, da))
    ambiguous = (bool(fa) != bool(fb)) or (bool(da) != bool(db))
    return (not conflict) and ambiguous and s >= 0.80

# --- load ---
items = json.load(open(os.path.join(OUT_DIR, "normalized.json")))
for i, it in enumerate(items):
    it["_i"] = i

# --- stage-2 image embeddings (written by embed_listings.py); powers the image-bridge candidates ---
import numpy as _numpy   # NOTE: `np` is a Counter later in this file — do not shadow it
_EMB = {}
_emb_path = os.path.join(OUT_DIR, "_embeddings.npz")
if os.path.exists(_emb_path):
    _z = _numpy.load(_emb_path); _EMB = {k: _z[k] for k in _z.files}

def _img_sim(a, b):
    ka = f'{a["platform"]}_{a["source_id"]}'; kb = f'{b["platform"]}_{b["source_id"]}'
    if ka in _EMB and kb in _EMB:
        return float(_numpy.dot(_EMB[ka], _EMB[kb]))   # vectors are L2-normalized → dot = cosine
    return None

# per-brand distinct flavours seen in the DATA → decides if a blank flavour is safe (single) or ambiguous (multi)
brand_flavours = defaultdict(set)
for it in items:
    if it.get("norm_brand"):
        brand_flavours[it["norm_brand"]] |= flavour_flags(it["norm_name"])

# --- data-driven DISTINCTIVE tokens (general flavour/variant discriminator; see same_product) ---
_STOPW = {"of", "the", "with", "and", "a", "for", "pack", "combo", "x", "ml", "l", "g", "kg", "gm",
          "ltr", "litre", "liter", "gram", "grams", "pcs", "pc", "free", "new", "value",
          # packaging / format / marketing NOISE (not a product difference) — aligned with the engine's own
          # golden-title clutter list (_FILLER): a word here must NEVER distinguish two products. NB: "can" is
          # intentionally NOT here (can vs bottle can be a real SKU difference; but "bottle" alone is clutter).
          "tetra", "tetrapack", "tetrapak", "box", "pouch", "jar", "refill", "carton", "ready", "eat",
          "buy", "get", "offer", "crunchy", "crispy", "snack", "snacks", "bottle", "pet", "tpk",
          "carbonated", "aerated", "flavoured", "flavored", "multipack", "refreshing", "value"}
# canonicalise percentages ("55%", "55 %", "55 percent" → "pct55") so a real spec like cocoa-% or a
# coffee:chicory ratio is a DISTINCTIVE variant word regardless of formatting. df still lets a CONSTANT
# percentage (e.g. "100%" juice/arabica, seen everywhere) fall out as generic — only VARYING %s discriminate.
_PCT = re.compile(r'(\d{1,3})\s*(?:%|percent\b)')
def _canon_toks(name):
    return _PCT.sub(r'pct\1', (name or "").lower()).split()
_tokdf = Counter()
_ntot = len(items) or 1
for it in items:
    _tokdf.update(set(_canon_toks(it.get("norm_name"))))
def _distinctive(it):
    brand_toks = set((it.get("norm_brand") or "").split())
    out = set()
    for t in set(_canon_toks(it.get("norm_name"))):
        if t in brand_toks or t in _STOPW or len(t) < 3 or t.isdigit():
            continue
        if _tokdf[t] / _ntot >= 0.6:                    # too common in this subcat → generic/format word
            continue
        out.add(_FLAV_SYN.get(t, t))                    # canonicalize synonyms (oats/oatmeal→oat) — veda-sourced
    return frozenset(out)
def _uniq_tokens(da, db):
    """Tokens in da that have NO fuzzy counterpart in db (substring or ≥0.82 char-similarity) — so
    spelling/morphology variants (krackjack≈krack jack, salty≈salt, biscuit≈biscuits) do NOT count as a
    real difference, but genuinely different variant words (peri vs tikka, yellow vs pink) do."""
    out = set()
    for t in da:
        if not any(t in u or u in t or SequenceMatcher(None, t, u).ratio() >= 0.82 for u in db):
            out.add(t)
    return out
_brand_distinct = defaultdict(set)                      # brand → {distinctive-sets seen}
for it in items:
    d = _distinctive(it)
    if d and it.get("norm_brand"):
        _brand_distinct[it["norm_brand"]].add(d)
# A brand is truly MULTI-VARIANT only if it has two products that CONTRAST (each carries a distinctive
# token the other lacks — e.g. Red Bull yellow vs pink). Noise words alone (Frooti "refreshing") do NOT
# make it multi-variant, so a blank/short name on a single-real-variant brand still merges. (gold-tuned)
_brand_multivariant = {}
for br, sets in _brand_distinct.items():
    ss = [s for s in sets if s]
    mv = False
    for i in range(len(ss)):
        for j in range(i + 1, len(ss)):
            if _uniq_tokens(ss[i], ss[j]) and _uniq_tokens(ss[j], ss[i]):
                mv = True; break
        if mv:
            break
    _brand_multivariant[br] = mv

# --- union-find over cross-platform matches ---
parent = list(range(len(items)))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(x, y):
    parent[find(x)] = find(y)

edge_conf = {}   # (min index,max index) -> confidence
# block by (size, pack) to avoid O(n^2) across everything
blocks = defaultdict(list)
for it in items:
    blocks[(it.get("qty_family"), it["qty_ml_or_g"], it["pack_count"])].append(it)

unverified_single = set()   # listings with a plausible-but-unresolved counterpart → never "single"
unverified_pairs = []       # the actual pairs → review queue (judge → VLM → human)
image_cands = []       # brand-bridged image candidates (stage 3) — NEVER unioned here; the judge decides

# stage-5 FEEDBACK: pairs the cascade already ruled DIFFERENT (→ single). Once resolved, do NOT re-hold
# them — the hold is released and each side can earn 'single'. (matched verdicts are unioned below.)
def _cascade_single_keys():
    p = os.path.join(OUT_DIR, "_cascade_single.json")
    out = set()
    if os.path.exists(p):
        for c in json.load(open(p)):
            out.add(frozenset({(c["a"]["platform"], str(c["a"]["source_id"])),
                               (c["b"]["platform"], str(c["b"]["source_id"]))}))
    return out
_resolved_diff = _cascade_single_keys()

def _pk(a, b):
    return frozenset({(a["platform"], str(a["source_id"])), (b["platform"], str(b["source_id"]))})

for key, group in blocks.items():
    for x in range(len(group)):
        for y in range(x+1, len(group)):
            a, b = group[x], group[y]
            if a["platform"] == b["platform"]:
                continue                        # don't merge within a platform
            ok, conf = same_product(a, b)
            if ok:
                union(a["_i"], b["_i"])
                e = (min(a["_i"], b["_i"]), max(a["_i"], b["_i"]))
                edge_conf[e] = conf
            else:
                # TEXT rule said no. If the ONLY reason is the brand-string and the PHOTOS match,
                # it's an image candidate for the judge (not merged here — precision stays with the judge).
                s = _img_sim(a, b)
                if image_bridge(a, b, s):
                    image_cands.append((a, b, round(s, 3) if s is not None else None))
                elif _plausible_unverified(a, b, s) and _pk(a, b) not in _resolved_diff:
                    # plausible but unresolved → neither side may be claimed 'single'
                    # (skip if stage-5 cascade already ruled this pair DIFFERENT → hold released)
                    unverified_single.add(a["_i"]); unverified_single.add(b["_i"])
                    unverified_pairs.append((a, b, round(s or 0, 3)))

# --- FEEDBACK LOOP: apply CONFIRMED merges (double-verified) as PERMANENT unions ---
# Two sources: stage-4 image-confirmed (both judges SAME) + stage-5 cascade-matched (2-of-3 checks SAME).
# Both were candidates the TEXT rules missed. Union-find collapses chains → distinct products (no pair
# inflation). Applied post-block so a confirmed pair unions even if size/pack put the two in different blocks.
_sid2i = {(it["platform"], str(it["source_id"])): it["_i"] for it in items}
for _fname, _label, _c in (("_image_confirmed.json", "stage-4 image", 0.95),
                           ("_cascade_matched.json", "stage-5 cascade", 0.9)):
    _p = os.path.join(OUT_DIR, _fname)
    _applied = 0
    if os.path.exists(_p):
        for c in json.load(open(_p)):
            ia = _sid2i.get((c["a"]["platform"], str(c["a"]["source_id"])))
            ib = _sid2i.get((c["b"]["platform"], str(c["b"]["source_id"])))
            if ia is not None and ib is not None and find(ia) != find(ib):
                union(ia, ib)
                edge_conf[(min(ia, ib), max(ia, ib))] = _c
                _applied += 1
        print(f"feedback: applied {_applied} {_label} confirmed merges (union-find)")

# --- build components (master products) ---
comps = defaultdict(list)
for it in items:
    comps[find(it["_i"])].append(it)

# ---- GOLDEN TITLE ---------------------------------------------------------
# Real mapping engines don't BORROW one platform's name — they build a single
# canonical ("golden") title. We pick the most DESCRIPTIVE raw name (the one
# carrying the variant words, so we never drop "Zero Sugar"/"Mocha"), polish out
# platform clutter ("Pet Bottle", "Soft Drink", "(750 ml)", "| marketing tail"),
# then stamp a normalized size. The 3 raw names stay in the data as as-listed proof.
_JUNK_PAREN = re.compile(r"\((?:[^)]*\d[^)]*|[^)]*pack[^)]*|[^)]*combo[^)]*)\)", re.I)
_SIZE_TXT = re.compile(r"\b\d+(?:\.\d+)?\s?(?:ml|l|ltr|litre|liter|kg|g)s?\b", re.I)
# category-agnostic platform clutter (NOT "can" — can vs bottle is a real SKU difference)
_FILLER = re.compile(
    r"\b(pet bottle|pet|bottle|tetra ?pa?c?k|tpk|pack of \d+|combo pack|combo|carton|"
    r"soft drinks?|cold drinks?|carbonated beverage|carbonated|aerated|"
    r"diets? (?:&|and) lights?|flavou?red?|value pack|multipack|no added preservatives)\b", re.I)

def _size_label(qty, pack, measure="ml"):
    # measure-aware label across all 4 FMCG families: weight→g/kg, volume→ml/L, count→pcs, length→m.
    if qty is None:
        s = ""
    elif measure == "piece":
        s = f"{qty} pc" if qty == 1 else f"{qty} pcs"
    elif measure == "m":
        s = f"{qty:g} m"
    else:
        big, small = ("kg", "g") if measure == "g" else ("L", "ml")
        s = f"{qty/1000:g} {big}" if qty >= 1000 else f"{qty} {small}"   # 1000->1 kg/L, 2250->2.25
    if pack and pack > 1:
        s += f" (Pack of {pack})"
    return s

def _dedupe_words(s, brand):
    """Drop only ADJACENT duplicate words (e.g. 'Cola Cola' -> 'Cola'). Never touch the brand."""
    out = []
    for w in s.split():
        if out and out[-1].lower() == w.lower(): continue
        out.append(w)
    return " ".join(out)

def _clean(name, brand=""):
    if not name: return ""
    n = name.split("|")[0]
    n = _JUNK_PAREN.sub(" ", n)
    n = _SIZE_TXT.sub(" ", n)
    n = _FILLER.sub(" ", n)
    n = re.sub(r"\(\s*\)", " ", n)                     # kill empty () left after junk removal
    n = re.sub(r"\s+[-–]+\s+", " ", n)                 # kill separator dashes, keep 'Coca-Cola'
    n = re.sub(r"\s+", " ", n).strip(" -,·")
    return _dedupe_words(n, brand)

def golden_title(members, ml, pack, variant, brand=""):
    toks = set()
    for t in (variant or "").split("+"):
        t = t.strip()
        if not t or t == "regular": continue
        toks |= set(re.split(r"[^a-z0-9]+", t.replace("zerosugar", "zero sugar")))
    toks = {t for t in toks if t}
    cands, seen = [], set()
    for m in members:
        c = _clean(m.get("name") or "", brand)
        if not c or c.lower() in seen: continue
        seen.add(c.lower())
        score = sum(1 for t in toks if t in c.lower())
        cands.append((score, len(c), c))
    if not cands:
        return ""
    cands.sort(reverse=True)                            # most variant words, then longest
    measure = (members[0].get("qty_unit") or "ml").lower()   # base unit: g / ml / piece / m
    size = _size_label(ml, pack, measure)
    return f"{cands[0][2]} · {size}" if size else cands[0][2]

masters = []
for _, members in comps.items():
    plats = {m["platform"] for m in members}
    matches = {}
    extras = []                       # same-platform collisions kept here (never dropped)
    byplat = defaultdict(list)
    for m in members:
        byplat[m["platform"]].append(m)
    for plat, ms in byplat.items():
        ms = sorted(ms, key=lambda r: r["price"])   # cheapest as primary
        best = ms[0]
        matches[plat] = {"source_id": best["source_id"], "price": best["price"],
                         "mrp": best["mrp"], "in_stock": best["in_stock"], "name": best.get("name")}
        for ex in ms[1:]:             # keep the rest -> nothing lost (reconciler-safe)
            extras.append({"platform": plat, "source_id": ex["source_id"], "price": ex["price"],
                           "mrp": ex["mrp"], "in_stock": ex["in_stock"], "name": ex.get("name")})
    # confidence = min edge confidence within component (if any edges)
    idxs = [m["_i"] for m in members]
    econf = [c for (i, j), c in edge_conf.items() if i in idxs and j in idxs]
    conf = round(min(econf), 2) if econf else None
    unverified_claim = False        # reset PER product (must not leak across the loop)
    if extras:
        status = "human"    # same-platform collision -> ambiguous, needs a look
    elif len(plats) >= 2:
        status = "auto" if (conf or 0) >= 0.90 else ("agent" if (conf or 0) >= 0.80 else "human")
    else:
        # "single" is a CLIENT-FACING CLAIM ("no one else sells this"). Only assign it when we
        # actually checked and found NO plausible counterpart. Otherwise → review (self-correcting).
        if any(m["_i"] in unverified_single for m in members):
            status = "human"
            unverified_claim = True
        else:
            status = "single"   # verified: no plausible cross-app counterpart

    # sanity: matched platforms should have SIMILAR prices. Big DISAGREEMENT =
    # likely a bad match or bad pack/size data → quarantine. Category-INDEPENDENT
    # (replaces the old soft-drinks-specific ₹/100ml magic number — MAP-003/005).
    flag_reason = None
    if unverified_claim:
        flag_reason = "plausible cross-app counterpart NOT verified — not safe to claim 'single'"
    if len(plats) >= 2:
        prices = [e["price"] for e in matches.values() if e.get("price")]
        if prices and min(prices) > 0 and max(prices) / min(prices) >= PRICE_DISAGREE_RATIO:
            status = "human"
            gap = round((max(prices) / min(prices) - 1) * 100)
            flag_reason = f"prices disagree {gap}% across platforms — verify match/data"
    brand = next((m.get("norm_brand") for m in members if m.get("norm_brand")), None)
    vflags = set()
    for mm in members:
        vflags |= variant_flags(mm["norm_name"])
    # fold confirmed add-in tokens into the signature so "+malai" ≠ plain get distinct ids/titles (D-039)
    for mm in members:
        nm = (mm.get("norm_name") or "").split()
        for t in _TIERS:
            if (mm["qty_ml_or_g"] == t["qty"] and mm.get("pack_count") == t["pack"]
                    and mm.get("norm_brand") == t["brand"] and t["token"] in nm):
                vflags.add("+" + t["token"])
    variant = "+".join(sorted(vflags)) or "regular"
    identity_key = f"{members[0]['subcategory']}|{brand}|{members[0]['qty_ml_or_g']}|{members[0]['pack_count']}|{variant}"
    masters.append({
        "master_id": None,              # assigned from persistent catalog below
        "_identity_key": identity_key,
        "display_name": golden_title(members, members[0]["qty_ml_or_g"], members[0]["pack_count"], variant, brand),
        "brand": brand,
        # COMPANY carried up from the member listings (stamped there by the normalizer from the veda
        # brand registry). Needed at PRODUCT level for rival mapping's "don't fight your own teammate"
        # rule (Sunfeast vs Bingo are both ITC). All members share a brand, so they share a company;
        # take the first non-blank. Blank stays blank — never guessed.
        "company": next((m.get("company") for m in members if m.get("company")), ""),
        "variant": variant,
        "qty_ml_or_g": members[0]["qty_ml_or_g"],
        "pack_count": members[0]["pack_count"],
        "platforms": sorted(plats),
        "n_platforms": len(plats),
        "matches": matches,
        "extras": extras,
        "confidence": conf,
        "review_status": status,
        "flag_reason": flag_reason,
    })

# assign stable Clymin ids via the persistent catalog (deterministic order = by identity)
for m in sorted(masters, key=lambda x: x["_identity_key"]):
    m["master_id"] = get_id(m["_identity_key"])
json.dump(_catalog, open(CATALOG_PATH, "w"), indent=2, ensure_ascii=False)
for m in masters:
    del m["_identity_key"]

# --- GUARD (flavour-in-tail): flag listings whose `flavour` field is set but got STRIPPED from
# norm_name (flavour hidden in a '|' tail). These would cause false HELDs if a gate re-read norm_name.
# It's an ALARM, not a fix — it tells us to add the pattern/flavour to veda for new categories. ---
_tail_lost = [it for it in items
              if (it.get("flavour") and str(it["flavour"]).lower() != "regular"
                  and not flavour_flags(it.get("norm_name")))]
if _tail_lost:
    print(f"⚠ GUARD flavour-in-tail: {len(_tail_lost)} listings have a flavour that norm_name dropped "
          f"(e.g. {_tail_lost[0].get('name','')[:50]!r}) — matcher uses the flavour field (fixed); "
          f"add any NEW flavour words to veda.")

# sort: multi-platform first, then by size
masters.sort(key=lambda m: (-m["n_platforms"], -(m["qty_ml_or_g"] or 0)))

json.dump(masters, open(os.path.join(OUT_DIR, "mapped.json"), "w"), indent=2, ensure_ascii=False)

# --- stage-3 image candidates (brand-bridged pairs the TEXT rule missed) → go to the 2 judges, NOT merged here ---
def _rec(x):
    return {"platform": x["platform"], "source_id": x["source_id"],
            "name": x.get("name") or x.get("norm_name", ""), "brand": x.get("norm_brand") or x.get("brand", ""),
            "qty_ml_or_g": x["qty_ml_or_g"], "qty_unit": x.get("qty_unit", ""), "pack_count": x["pack_count"]}
img_out = [{"a": _rec(a), "b": _rec(b), "img_sim": s} for a, b, s in image_cands]
json.dump(img_out, open(os.path.join(OUT_DIR, "_image_candidates.json"), "w"), indent=2, ensure_ascii=False)

# review queue: plausible-but-unverified pairs (why we refuse to call either side "single")
rev_out = [{"a": _rec(a), "b": _rec(b), "img_sim": s} for a, b, s in unverified_pairs]
json.dump(rev_out, open(os.path.join(OUT_DIR, "_review_pairs.json"), "w"), indent=2, ensure_ascii=False)

# flat CSV
csv_path = os.path.join(OUT_DIR, "mapped.csv")
with open(csv_path, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["master_id","display_name","brand","company","qty_ml_or_g","pack_count","n_platforms",
                "blinkit_price","instamart_price","zepto_price","confidence","review_status"])
    for m in masters:
        g = m["matches"]
        w.writerow([m["master_id"], m["display_name"], m["brand"], m.get("company",""),
                    m["qty_ml_or_g"], m["pack_count"],
                    m["n_platforms"],
                    g.get("blinkit",{}).get("price",""), g.get("instamart",{}).get("price",""),
                    g.get("zepto",{}).get("price",""), m["confidence"], m["review_status"]])

# summary
from collections import Counter
np = Counter(m["n_platforms"] for m in masters)
st = Counter(m["review_status"] for m in masters)
multi = [m for m in masters if m["n_platforms"] >= 2]
print("="*66)
print("GARUDA · Mapper")
print("="*66)
print(f"master products         : {len(masters)}")
print(f"  on 3 platforms        : {np.get(3,0)}")
print(f"  on 2 platforms        : {np.get(2,0)}")
print(f"  on 1 platform (single): {np.get(1,0)}")
print(f"review_status           : {dict(st)}")
print(f"image candidates (brand-bridged → judge): {len(image_cands)}  [embeddings loaded: {len(_EMB)}]")
print(f"\nwrote: garuda-intel/soft-drinks/mapped.json  +  mapped.csv")
print(f"\n--- cross-platform matches (up to 15) ---")
for m in multi[:15]:
    g = m["matches"]
    b = g.get("blinkit",{}).get("price","-"); i = g.get("instamart",{}).get("price","-"); z = g.get("zepto",{}).get("price","-")
    print(f"  {m['display_name'][:34]:<34} {str(m['qty_ml_or_g'])+'ml':>7} x{m['pack_count']} | B:{b} I:{i} Z:{z} | conf {m['confidence']} {m['review_status']}")

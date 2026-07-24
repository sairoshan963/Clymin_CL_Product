#!/usr/bin/env python3
"""
Garuda · RIVAL — our own config. NO ENGINE IMPORTS.

WHY THIS FILE EXISTS
--------------------
Every rival module used to do `import subcategories as SC` — an engine module. That broke the
isolation rule three times over: rival code must not import engine code, only READ its outputs.
(Roshan, repeatedly: "maintain all the isolations ... why are you using mapping engine tools".)

But the better reason is ownership, not safety. The two engines ask OPPOSITE questions:
    matcher : "are these the SAME product?"
    rival   : "are these DIFFERENT products that COMPETE?"
A tool shaped for the first is the wrong shape for the second. Owning our own config/labels/page/
gate is what lets rival evolve on its own terms — and it makes a future repo split nearly free,
since after this file rival crosses the line only via DATA, never via code.

# COPIED FROM garuda/src/subcategories.py (PINCODE, CITY, SNAPSHOT, out_dir, CONFIG keys)
# on 2026-07-21 — resync if the original changes. stage5_gate fails if these paths stop
# resolving, so drift turns the gate RED instead of failing silently.
"""
import json, os, re, collections


def same_brand(a, b):
    """SAME brand family — robust to the ENGINE's inconsistent norm_brand (IMP-8, 2026-07-23): the same
    product line gets split brand-slots ('bingo' vs 'bingo mad angles' vs 'bingo!'), which made a product
    rival ITSELF. Two brands are the same if equal OR one's tokens are a PREFIX of the other's
    ('bingo' ⊂ 'bingo mad angles' = same sub-brand). Kills the self-rival WITHOUT over-blocking
    (sunfeast dark fantasy ≠ sunfeast mom's magic — they diverge at token 2). Punctuation-insensitive."""
    ta = re.sub(r"[^a-z0-9 ]", " ", (a or "").lower()).split()
    tb = re.sub(r"[^a-z0-9 ]", " ", (b or "").lower()).split()
    if not ta or not tb:
        return (a or "").strip().lower() == (b or "").strip().lower()
    n = min(len(ta), len(tb))
    return ta[:n] == tb[:n]


_CANON_MAP = None
def load_canonical_map():
    """The AI-clustered canonical-brand map (garuda-veda/brand_canonical.json) — SHARED veda DATA, read
    the same way by the mapping engine's normalizer. Collapses the engine's inconsistent norm_brand
    ('nestle kitkat'/'kitkat'/'kit-kat' -> 'KitKat') so a product never rivals itself, while keeping
    genuinely different brands (5 Star vs Fuse) apart. Rival reads veda DATA, never engine code."""
    global _CANON_MAP
    if _CANON_MAP is None:
        p = os.path.join(VEDA, "brand_canonical.json")
        _CANON_MAP = (json.load(open(p)).get("map", {})) if os.path.exists(p) else {}
    return _CANON_MAP


def map_canonical(norm_brand, company, cmap=None):
    """Canonical brand from the AI map, or None if this brand isn't mapped (caller falls back to the
    data-driven umbrella heuristic). Lowercased so canonical values compare cleanly."""
    if cmap is None:
        cmap = load_canonical_map()
    v = cmap.get(f"{(company or '').strip().lower()}||{(norm_brand or '').strip().lower()}")
    return v.strip().lower() if v else None


def recover_brand_from_name(name, company, cmap=None):
    """Last-resort brand recovery for the DEGENERATE case: the engine stored norm_brand as just the
    company ('nestle') and threw the brand away — but the product NAME still carries it ('Nestle KitKat
    4 Fingers'). Scan the name for a known brand string of THIS company (from the canonical map) and
    return its canonical. Fires ONLY when the brand field is degenerate/unmapped, so it can only improve
    — and only matches this company's own brands, so no cross-brand over-block."""
    if cmap is None:
        cmap = load_canonical_map()
    co = (company or "").strip().lower()
    if not co:
        return None
    n = " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (name or "").lower())) + " "
    nj = n.replace(" ", "")
    cands = [(k.split("||", 1)[1], v.strip().lower()) for k, v in cmap.items() if k.startswith(co + "||")]
    for bs, canon in sorted(cands, key=lambda x: -len(x[0])):     # longest brand string first
        if canon == co:                                           # skip the degenerate→company entries
            continue
        if (" " + bs + " ") in n or bs.replace(" ", "") in nj:
            return canon
    return None


def build_brand_umbrella(norm_brands_by_company):
    """Detect UMBRELLA prefixes per company, data-driven (works on any FMCG shelf). The engine's
    norm_brand is inconsistent — the SAME brand shows up with and without a company/umbrella prefix
    ('kitkat' vs 'nestle kitkat', 'red label' vs 'brooke bond red label'). A leading token is the
    UMBRELLA (not the brand) when, within one company, >=2 DISTINCT brands share it and DIFFER at the
    next token ('brooke bond' → 3 roses / red label / taj mahal). Returns {company: {(depth, token)}}.
    Stripping these collapses one brand to one canonical value WITHOUT merging genuinely different brands
    (measured: 3 Roses vs Red Label stay distinct, 0 over-block)."""
    umb = {}
    for co, brands in norm_brands_by_company.items():
        if not co:
            continue
        distinct = {b for b in brands if b}
        pref = set()
        for depth in range(3):
            # group DISTINCT brands by their leading prefix[0:depth+1]; a prefix shared by >=2 distinct
            # brands means the token at `depth` is part of the company/umbrella, not the brand itself
            # ('brooke bond' → 3 roses / red label / taj mahal). Multi-token umbrellas handled (unlike v1).
            grp = collections.defaultdict(set)
            for b in distinct:
                t = b.split()
                if len(t) > depth:
                    grp[tuple(t[:depth + 1])].add(b)
            for prefix_tuple, brs in grp.items():
                if len(brs) >= 2:
                    pref.add((depth, prefix_tuple[-1]))
        umb[co] = pref
    return umb


def _canon_tokens(nb):
    # drop punctuation WITHOUT inserting a space (kit-kat -> kitkat, sid's -> sids); split only on spaces
    return re.sub(r"[^a-z0-9 ]", "", (nb or "").lower()).split()


def canonical_brand(norm_brand, company, umbrella):
    """The distinctive brand = norm_brand with its company/umbrella prefix stripped + punctuation
    normalized ('nestle kitkat' -> 'kitkat', 'brooke bond red label' -> 'red label', 'kit-kat' ->
    'kitkat'). Collapses the engine's inconsistent norm_brand to ONE canonical brand so 'KitKat vs
    KitKat' self-rivals are caught, while 3 Roses vs Red Label (different distinctive word) stay
    separate. If stripping empties it (a degenerate company-only norm_brand like 'nestle'), fall back
    to the un-stripped tokens rather than match everything."""
    t = _canon_tokens(norm_brand)
    pref = umbrella.get((company or "").strip().lower(), set())
    i = 0
    while i < len(t) and (i, t[i]) in pref:
        i += 1
    return " ".join(t[i:]) or " ".join(t)


def _name_tokens(s):
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).split()


def _leading_shared(ta, tb):
    n = 0
    for x, y in zip(ta, tb):
        if x != y:
            break
        n += 1
    return n


def same_family(name_a, brand_a, co_a, name_b, brand_b, co_b):
    """Same brand FAMILY / same product — blocks a product rivalling ITSELF or its own sub-brand line
    when the engine's norm_brand is spelled inconsistently (IMP-8b, 2026-07-23). The token-prefix
    same_brand() only caught CLEAN splits (bingo ⊂ bingo mad angles); it MISSED the messy ones the
    stage-6 review surfaced — 'munch' vs 'nestle munch', 'bournville' vs 'cadbury bournville', Red Label
    normalised 4 ways — so a product was shown competing with itself (26 leaked pairs across choc/tea/
    cookies/noodles). Two products are the same family if:
      (1) same_brand(norm_brand)  — the clean-prefix case, OR
      (2) SAME company AND their product NAMES are the same sub-brand line, via EITHER:
          - a >=3-token leading PREFIX (same line, differ only in a size/variant suffix:
            'Cadbury Bournville Rich Cocoa 70%' vs '... 50%'), OR
          - token SUBSET: every token of the shorter name is in the longer (umbrella/prefix dup:
            '3 Roses Dust Tea' ⊆ 'Brooke Bond 3 Roses Dust Tea').
    CONSERVATIVE by design — and this is WHY Jaccard was rejected: a genuine cross-brand same-company
    RIVAL keeps a DISTINCTIVE brand token even when the descriptive tail matches. 'Coca-Cola Cola Soft
    Drink 300ml' vs 'Thums Up Cola Soft Drink 300ml' (both Coca-Cola COMPANY, THE cola rivalry) share
    'cola soft drink 300 ml' but neither is a prefix or subset of the other (coca-cola∉Thums, thums∉Coke)
    → SURVIVES as a rival. Jaccard wrongly killed it (shared descriptors outweighed the brand token).
    Company is the only consistent brand signal here (norm_brand AND brand_core both drift). A
    Tiger-vs-Good-Day call is left to a human — this kills only the CLEAR self / same-sub-brand.
    RESIDUAL (deferred): misspelling dups ('Otoki' vs 'Ottogi') are neither prefix nor subset — those are
    an UNDER-GROUPING/dedup issue (same product listed twice), not the rival rule."""
    if same_brand(brand_a, brand_b):
        return True
    ca = (co_a or "").strip().lower()
    cb = (co_b or "").strip().lower()
    if not ca or ca != cb:
        return False
    ta, tb = _name_tokens(name_a), _name_tokens(name_b)
    if not ta or not tb:
        return False
    if _leading_shared(ta, tb) >= 3:
        return True
    sa, sb = set(ta), set(tb)                 # token SUBSET (shorter ⊆ longer), min 2 tokens
    small, big = (sa, sb) if len(sa) <= len(sb) else (sb, sa)
    return len(small) >= 2 and small <= big


_MULTIPACK_RE = re.compile(
    r"\bpack of\b|\bpack-of\b|\b\d+\s*in\s*1\b|\bcombo\b|\bmulti[\s-]?pack\b|"
    r"\bfamily pack\b|\b\d+\s*x\s*\d+\b|\b\d+\s*-\s*pack\b", re.I)


def is_multipack_name(name):
    """Does the NAME itself declare a multipack? Needed because pack_count is UNRELIABLE — a '12 in 1'
    or 'Pack of 2' can carry pack_count=1 with the units baked into the size (qty=840g)."""
    return bool(_MULTIPACK_RE.search(name or ""))


def data_reliable(rec):
    """True ONLY for a clean SINGLE we can score honestly. Multipacks are quarantined to the
    'missing-data' bucket, because pack structure is encoded INCONSISTENTLY across the scrape — the same
    12-pack shows up as qty=60g×pack12 (clean), qty=840g×pack1 (units baked into qty), and qty=840g×pack2
    (hybrid) — so per-unit size AND price cannot be derived reliably. (Roshan 2026-07-23: 'single vs
    single, multi vs multi — but FIRST collect the data correctly; if no data, leave it in a missing-data
    section, don't guess.') Reliable = has a size + a positive price + a genuine single (pack_count==1,
    not multipack-flagged, no multipack phrase in the name). When the scrape captures per-unit size +
    pack count consistently, multipacks graduate out of missing-data and multi-vs-multi scoring turns on."""
    if not str(rec.get("qty_ml_or_g") or "").strip():
        return False                                   # no size → can't band
    try:
        if float(rec.get("min_price") or 0) <= 0:
            return False                               # no price → can't tier
    except (TypeError, ValueError):
        return False
    try:
        if int(float(rec.get("pack_count") or 1)) != 1:
            return False                               # multipack via pack_count
    except (TypeError, ValueError):
        return False
    if str(rec.get("is_multipack") or "").strip().lower() in ("true", "1", "yes"):
        return False                                   # multipack flagged upstream
    return not is_multipack_name(rec.get("product_name") or rec.get("name") or "")  # hidden multipack in name


def size_label(qty, unit):
    """Measure-aware size string — weight g→g/kg, volume ml→ml/L, count→pcs. NO pack suffix (the HTML
    adds ×N itself). Fixes the hardcoded 'ml' in the review/filter pages: a SOLID must read g/kg, not ml.
    # COPIED FROM garuda/src/mapper.py::_size_label on 2026-07-23 — resync if the original changes."""
    try:
        q = float(qty)
    except (TypeError, ValueError):
        return str(qty or "")
    u = (unit or "").strip().lower()
    if u in ("g", "gm", "gram", "grams", "kg"):
        return f"{q/1000:g} kg" if q >= 1000 else f"{q:g} g"
    if u in ("ml", "l", "ltr", "litre", "liter"):
        return f"{q/1000:g} L" if q >= 1000 else f"{q:g} ml"
    if u in ("pc", "pcs", "piece", "pieces", "n", "count"):
        return f"{q:g} pc" if q == 1 else f"{q:g} pcs"
    if u:
        return f"{q:g} {u}"          # length (m/cm) or any other STATED unit — show it, never fake 'ml'
    return f"{q:g}"                   # unit unknown -> number only (blank beats a wrong 'ml')


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
INTEL = os.path.join(ROOT, "garuda-intel")            # the ENGINE's tree — we only READ from it
VEDA = os.path.join(ROOT, "garuda-veda")              # SHARED knowledge (brand registry) — read only
# RIVAL's OWN knowledge (2026-07-21). Type/flavour vocabularies and container-form vocabularies are
# RIVAL knowledge, not engine knowledge — the engine never reads them. They were sitting in the
# shared garuda-veda/ folder, which was the wrong house. Rival now owns its code, config, data AND
# knowledge; garuda-veda keeps only what BOTH engines genuinely share (brand_registry.json).
RIVAL_VEDA = os.path.join(ROOT, "garuda-rival-veda")
# RIVAL's OWN output tree (2026-07-21, Roshan). Rival used to write into
# garuda-intel/<cat>/<sub>/rivals/ — inside the engine's house. That was a leftover from before
# rival was isolated. Now that rival owns its code and its config, it owns its data too:
#   * an engine run can never touch or wipe our output
#   * a future repo split is "move one folder", nothing else
#   * the two trees can be gitignored differently
# We still READ garuda-intel (catalog + normalised listings). Reading engine OUTPUT is allowed;
# writing into the engine's TREE is what this stops.
RIVAL_INTEL = os.path.join(ROOT, "garuda-rival-intel")

# location stamp — every rival output row carries these (standing rule: tag location on every output)
PINCODE = "560001"
PINCODE_CITY = {"560001": "Bangalore"}
CITY = PINCODE_CITY.get(PINCODE, "Unknown")
SNAPSHOT_DATE = os.environ.get("GARUDA_SNAPSHOT_DATE", "2026-06-29")

# ---- what rival reads from the mapping engine (its OUTPUTS, never its code) ----
# REQUIRED: normalized.json per shelf (cheap stage-2 output).  OPTIONAL: CATALOG below.
CATALOG = os.path.join(INTEL, "products_global.json")          # stage 3.5 deduped catalog — OPTIONAL
#   (2026-07-22) rival no longer DEPENDS on the catalog: category is resolved from the folder structure
#   and rival does its own grouping. The catalog is used only for the OPTIONAL stage-3 cross-check and
#   the production path (inherit the engine's verified grouping). Rival runs on the cheap path without it.
BRAND_REGISTRY = os.path.join(VEDA, "brand_registry.json")     # shared knowledge, one copy


def subcat_dir(sub):
    """The engine's output folder for a subcategory. Resolved from the catalog itself (which
    records each product's category) so we never hardcode the cat/sub tree."""
    cat = _cat_of(sub)
    return os.path.join(INTEL, cat, sub) if cat else None


def normalized(sub):
    """Engine stage-2 output for this shelf — listing attributes (sugar, form, image_url, ids)."""
    d = subcat_dir(sub)
    return os.path.join(d, "normalized.json") if d else None


def rivals_dir(sub):
    """Where rival WRITES: garuda-rival-intel/<cat>/<sub>/. Rival owns everything under here and
    nothing outside it. Mirrors the engine's cat/sub shape so paths stay predictable."""
    cat = _cat_of(sub)
    if not cat:
        return None
    p = os.path.join(RIVAL_INTEL, cat, sub)
    os.makedirs(p, exist_ok=True)
    return p


def labels(sub):
    """Our own type/flavour vocabulary for this shelf — rival knowledge, not engine knowledge."""
    return os.path.join(RIVAL_VEDA, f"product_types_{sub.replace('-', '')}.json")


def _cfg(sub):
    cfg_path = os.path.join(RIVAL_VEDA, "rival_config.json")
    cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else {}
    return (cfg.get("subcategories") or {}).get(sub, {}), (cfg.get("default") or {})


def bands(sub):
    """Where stage 3.5 (band setter) writes the DATA-DERIVED size + price bands for this shelf."""
    d = rivals_dir(sub)
    return os.path.join(d, "bands.json") if d else None


def _bands(sub):
    p = bands(sub)
    return json.load(open(p)) if p and os.path.exists(p) else {}


def size_delta(sub):
    """Per-subcategory size-band tolerance. Precedence: the DATA-DERIVED value from stage 3.5
    (bands.json) > a hand-set rival_config.json entry > default 0.15. Each shelf has its own size
    ladder, so the delta is per-shelf and (once the band setter runs) derived from the data itself."""
    b = _bands(sub)
    if "size_delta" in b:
        return b["size_delta"]
    s, d = _cfg(sub)
    return s.get("size_delta", d.get("size_delta", 0.15))


def price_ratio(sub):
    """Max allowed max/min PRICE ratio between two rivals (the tier cutoff — kills the ₹100-vs-₹300
    cross-tier wrong rival). DATA-DERIVED per shelf by stage 3.5 (bands.json). Default 999 = no price
    filter until the band setter has run, so existing behaviour is unchanged for un-banded shelves."""
    b = _bands(sub)
    if "price_ratio" in b:
        return b["price_ratio"]
    s, d = _cfg(sub)
    return s.get("price_ratio", d.get("price_ratio", 999.0))


def single_max(sub):
    """Max size (base g/ml) a GENUINE single reaches on this shelf. Above it, a product resolved as a
    'single' is really a HIDDEN multipack (units baked into the size, e.g. Maggi 840g with pack_count=1)
    → the pack resolver quarantines it to missing-data instead of scoring a false 840g single. Per-shelf
    CATEGORY parameter: set it ONLY for UNIT-based shelves (noodles/chips ~120-150 g) where a large size
    cannot be a real single; leave 0 (off) for shelves with genuine large containers (oil 5 L, ghee 1 kg)
    so they are never touched. The size envelope can't derive this itself — it's polluted by the very
    hidden packs — so it is an explicit shelf parameter (like form_matters), NOT a per-product hardcode."""
    s, d = _cfg(sub)
    return s.get("single_max_ml_g", d.get("single_max_ml_g", 0))


def trust_clip_form(sub):
    """Does this shelf trust CLIP zero-shot for form? Default True (obvious forms like can/bottle).
    False for form-critical shelves where forms are visually subtle (ghee: jar/tin/pouch ~84% on
    CLIP) -> skip CLIP, use text -> Claude vision -> blank instead."""
    s, d = _cfg(sub)
    return s.get("trust_clip_form", d.get("trust_clip_form", True))


def form_matters(sub):
    """Does FORM separate products on this shelf? Default True (ghee jar≠tin, drinks can≠bottle).
    Set False for shelves where the container form is NOT a competitive distinction (e.g. a shelf where
    a shopper picks the same product regardless of pack shape) -> the strict form gate is switched OFF
    for that shelf, so a blank form never HOLDS a product and rivals pair regardless of form. Per-shelf
    because form-relevance differs by category (Roshan 2026-07-22)."""
    s, d = _cfg(sub)
    return s.get("form_matters", d.get("form_matters", True))


def name_facets(sub):
    """Segment attributes parsed from the product NAME that gate rivals on this shelf — cocoa% (chocolate),
    SPF (sunscreen), ABV (beer), fat% (dairy)... Config-declared per shelf as
    {facet: {"from_name": <regex with one numeric group>, "bands": [cut, cut, ...]}}. A NEW such facet is a
    CONFIG LINE, not engine code (Kind-3 facet, generalised). The gate fires ONLY when BOTH products carry
    the attribute, so the unlabelled majority is never over-separated (blank beats wrong)."""
    s, d = _cfg(sub)
    return s.get("name_facets", d.get("name_facets", {})) or {}


def facet_band(name, facet_cfg):
    """Value of one name-facet for a product. Two kinds:
      NUMERIC — {"from_name": regex, "bands": [cuts]} → band index by the captured number (e.g. bands [55,75,90]
        → <55=0, 55-75=1, 75-90=2, 90+=3), or None when the number is ABSENT (that facet then never gates it).
      CATEGORICAL — {"classes": {label: [keywords]}, "default": label} → the label whose keyword appears in the
        name, else `default`. Categorical facets classify EVERY product (default is non-None), so they always
        gate — e.g. a 'diet' ice-cream never rivals a 'regular' full-sugar one. Use for diet/sugar, functional
        (high-protein), grain (khapli/ancient) — segments defined by a name CLAIM, not a number."""
    classes = facet_cfg.get("classes")
    if classes:
        blob = (name or "").lower()
        for label, kws in classes.items():
            if any(re.search(r"\b" + re.escape(k.lower()) + r"\b", blob) for k in kws):
                return label
        return facet_cfg.get("default")
    pat = facet_cfg.get("from_name")
    if not pat:
        return None
    m = re.search(pat, name or "", re.I)
    if not m:
        return None
    try:
        val = float(m.group(1))
    except (TypeError, ValueError, IndexError):
        return None
    band = 0
    for cut in facet_cfg.get("bands", []):
        if val >= cut:
            band += 1
    return band


def extract_facets(name, sub, facets=None):
    """{facet_name: band_index or None} for every name-facet declared on this shelf. Precompute once per
    product; the matcher compares these dicts and gates only where both sides are non-None."""
    facets = name_facets(sub) if facets is None else facets
    return {f: facet_band(name, cfg) for f, cfg in facets.items()}


def forms(sub):
    """Which container forms exist on this shelf + the photo phrases that read them.
    Per-shelf because a bucket that does not exist cannot be wrongly assigned."""
    return os.path.join(RIVAL_VEDA, f"forms_{sub.replace('-', '')}.json")


_CAT_CACHE = {}


def _cat_of(sub):
    """Map a subcategory -> its category. Resolved from the FOLDER structure
    (garuda-intel/<cat>/<sub>/normalized.json), NOT from products_global.json (2026-07-22, decouple).
    WHY: rival only needs the CHEAP mapping half (stages 1-2 = extract + normalize+embed). The deduped
    catalog (products_global.json, stage 3.5) requires the COSTLY AI matching/judge stages — which rival
    does not need for POC (it does its own grouping). Resolving the category from the folder lets rival
    run on any shelf that has normalized.json, whether or not the full engine ran. The catalog stays
    available (CATALOG) for the OPTIONAL stage-3 cross-check and the production path."""
    if not _CAT_CACHE:
        import glob
        for nf in glob.glob(os.path.join(INTEL, "*", "*", "normalized.json")):
            parts = nf.split(os.sep)
            _CAT_CACHE.setdefault(parts[-2], parts[-3])   # <cat>/<sub>/normalized.json
    return _CAT_CACHE.get(sub)


def subcategories():
    """Every shelf that has normalized.json (rival can run on any of them — cheap path)."""
    if not _CAT_CACHE:
        _cat_of(None)
    return sorted(k for k in _CAT_CACHE if k)


def paths_ok(sub):
    """The paths rival needs must resolve — fails LOUDLY rather than silently reading nothing.
    Only normalized.json is REQUIRED (the cheap stage-2 output); products_global.json is NOT required
    (rival runs on the cheap path), so it is not checked here."""
    problems = []
    d = subcat_dir(sub)
    if not d or not os.path.isdir(d):
        problems.append(f"subcategory folder missing for {sub!r}")
    n = normalized(sub)
    if not n or not os.path.exists(n):
        problems.append(f"normalized.json missing for {sub!r} — run the engine's stages 1-2 "
                        f"(extract + normalize+embed) for this shelf first")
    return problems

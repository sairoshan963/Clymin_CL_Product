#!/usr/bin/env python3
"""
Garuda · Subcategory config (seed of the category taxonomy — decision #4)
Maps OUR subcategory -> each platform's folder/file. This is the config that
replaces hardcoded paths, so the SAME pipeline runs for any subcategory:
    GARUDA_SUBCAT=energy-drinks python3 garuda/src/blinkit_extractor.py
Grows as we add subcategories. (Handles platform granularity per OBS-008.)
"""
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_ROOT = os.path.join(ROOT, "garuda-data")   # raw scraped input data (local-only, NOT in git)
PINCODE = "560001"
# pincode → city (extend as Akash adds locations); CITY resolves from PINCODE, not hardcoded downstream (audit P1#16)
PINCODE_CITY = {"560001": "Bangalore"}
CITY = PINCODE_CITY.get(PINCODE, "Unknown")
# SNAPSHOT = which data pull this is (location@date). Stamps first_seen/last_seen in veda
# so cumulative knowledge knows WHEN/WHERE a brand/flavour was seen. Override via env.
SNAPSHOT = os.environ.get("GARUDA_SNAPSHOT", f"{PINCODE}@2026-06-29")

# path helpers per platform (folders are named differently on each platform)
def _bl(folder): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "drinks-juices", folder) if folder else None
def _in(folder): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", "cold-drinks-and-juices", folder) if folder else None
def _ze(name):   return os.path.join(DATA_ROOT, "zepto_56001", "cold-drinks-juices", f"cold-drinks-juices_{name}.html") if name else None

def _cd(bl, ins, ze):   # cold-drinks subcategory config; None = platform doesn't carry it
    return {"category": "cold-drinks-juices", "blinkit_dir": _bl(bl), "instamart_dir": _in(ins), "zepto_file": _ze(ze)}

# --- BISCUITS category path helpers (new, 2026-07-10) — testing the engine beyond drinks ---
def _bl_bis(f): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "bakery-biscuits", f) if f else None
def _in_bis(f): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", "biscuits-and-cakes", f) if f else None
def _ze_bis(n): return os.path.join(DATA_ROOT, "zepto_56001", "biscuits", f"biscuits_{n}.html") if n else None
def _bis(bl, ins, ze):
    return {"category": "biscuits", "blinkit_dir": _bl_bis(bl), "instamart_dir": _in_bis(ins), "zepto_file": _ze_bis(ze)}

# --- CHIPS & NAMKEEN category (2026-07-11). Instamart uses ONE combined folder; Blinkit/Zepto split. ---
def _bl_chip(f): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "chips-namkeen", f) if f else None
def _in_chip(f): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", f) if f else None
def _ze_chip(n): return os.path.join(DATA_ROOT, "zepto_56001", "munchies", f"munchies_{n}.html") if n else None
def _chip(bl, ins, ze):
    return {"category": "chips-namkeen", "blinkit_dir": _bl_chip(bl), "instamart_dir": _in_chip(ins), "zepto_file": _ze_chip(ze)}

# --- CHOCOLATES & SWEETS category (2026-07-13). ₹/100g. Blinkit sweets-chocolates/*, Instamart snacks-drinks/*
#     (only 'chocolates' + 'sweet-corner'), Zepto sweet-cravings_*.html. EXCLUDE merchandising overlaps
#     (premium, gift-pack, chocolate-packs, top-picks, zepto-cafe, syrups, pastries) — they double-count. ---
def _bl_choc(f): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "sweets-chocolates", f) if f else None
def _in_choc(f): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", f) if f else None
def _ze_choc(n): return os.path.join(DATA_ROOT, "zepto_56001", "sweet-cravings", f"sweet-cravings_{n}.html") if n else None
def _choc(bl, ins, ze):
    return {"category": "chocolates", "blinkit_dir": _bl_choc(bl), "instamart_dir": _in_choc(ins), "zepto_file": _ze_choc(ze)}

# --- TEA, COFFEE & MILK DRINKS category (2026-07-13). MIXED UNITS (Yash sheet "per 100g / per unit"):
#     powders (tea/coffee/green/mixes/nutrition) = ₹/100g; ready-to-drink (cold-coffee/iced-tea, milk-drinks/
#     shakes) = ₹/litre → per-subcat units in usecase-config. Blinkit tea-coffee-milk-drinks/*, Instamart
#     snacks-drinks/tea-coffee-and-milk-drinks/*, Zepto tea-coffee-more_*.html. EXCLUDE merchandising overlaps
#     (premium, top-deals, top-picks, imported, regional-favourites, zepto-cafe, syrups-mixes, cookies-and-rusks). ---
def _bl_tc(f): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "tea-coffee-milk-drinks", f) if f else None
def _in_tc(f): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", "tea-coffee-and-milk-drinks", f) if f else None
def _ze_tc(n): return os.path.join(DATA_ROOT, "zepto_56001", "tea-coffee-more", f"tea-coffee-more_{n}.html") if n else None
def _tc(bl, ins, ze):
    return {"category": "tea-coffee", "blinkit_dir": _bl_tc(bl), "instamart_dir": _in_tc(ins), "zepto_file": _ze_tc(ze)}

# --- OIL & GHEE category (2026-07-16) — the SIMPLE staples pilot. Apps split oil/ghee by TYPE across many
#     folders, so dirs here are LISTS (extractors accept a list of folders/files; the downstream distinct-
#     listing dedup removes any within-app overlap). Blinkit oil-ghee-masala/*, Instamart grocery-kitchen/
#     oils-and-ghee/*, Zepto atta-rice-oil-dals_*.html. Marketing groups (premium-brands, top-deals, healthy-*)
#     EXCLUDED — they double-count products already in the type folders. ---
def _bl_og(fs):
    base = os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "oil-ghee-masala")
    return [os.path.join(base, f) for f in fs] if fs else None
def _in_og(fs):
    base = os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "grocery-kitchen", "oils-and-ghee")
    return [os.path.join(base, f) for f in fs] if fs else None
def _ze_og(ns):
    base = os.path.join(DATA_ROOT, "zepto_56001", "atta-rice-oil-dals")
    return [os.path.join(base, f"atta-rice-oil-dals_{n}.html") for n in ns] if ns else None
def _og(bl, ins, ze):
    return {"category": "oil-ghee", "blinkit_dir": _bl_og(bl), "instamart_dir": _in_og(ins), "zepto_file": _ze_og(ze)}

# --- DAIRY category (2026-07-16) — the most familiar everyday shelf (Amul/Nandini). Dirs are LISTS.
#     Blinkit COMBINES cheese+butter in one folder; Zepto/Instamart split them → one `cheese-butter` subcat.
#     Scoped to the branded, matchable core (milk, paneer, curd-yogurt, cheese-butter); bread/eggs excluded
#     (loose/unbranded, low cross-app matchability) + marketing groups (gourmet/gut-friendly/high-protein). ---
def _bl_dy(fs):
    base = os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "dairy-bread-eggs")
    return [os.path.join(base, f) for f in fs] if fs else None
def _in_dy(fs):
    base = os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "fresh-items", "dairy-bread-and-eggs")
    return [os.path.join(base, f) for f in fs] if fs else None
def _ze_dy(ns):
    base = os.path.join(DATA_ROOT, "zepto_56001", "dairy-bread-eggs")
    return [os.path.join(base, f"dairy-bread-eggs_{n}.html") for n in ns] if ns else None
def _dy(bl, ins, ze):
    return {"category": "dairy", "blinkit_dir": _bl_dy(bl), "instamart_dir": _in_dy(ins), "zepto_file": _ze_dy(ze)}

# --- INSTANT-FOOD category (2026-07-21) — FIRST genuinely-new-category onboarding test (noodles).
#     Blinkit instant-food/<f>, Instamart snacks-drinks/<f>, Zepto packaged-food_<n>.html. ₹/100g style. ---
def _bl_if(f): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "instant-food", f) if f else None
def _in_if(f): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", f) if f else None
def _ze_if(n): return os.path.join(DATA_ROOT, "zepto_56001", "packaged-food", f"packaged-food_{n}.html") if n else None
def _if(bl, ins, ze):
    return {"category": "instant-food", "blinkit_dir": _bl_if(bl), "instamart_dir": _in_if(ins), "zepto_file": _ze_if(ze)}

# --- SAUCES & SPREADS (2026-07-24, FMCG batch rollout — SMALL batch) — Blinkit sauces-spreads/<f>,
#     Instamart snacks-drinks/sauces-and-spreads/<f>, Zepto breakfast-sauces_<n>.html (Zepto lumps ketchup
#     with other sauces → the type-labeller/rival gate separate them within the shelf). ---
def _bl_ss(f): return os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss", "sauces-spreads", f) if f else None
def _in_ss(f): return os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses", "snacks-drinks", "sauces-and-spreads", f) if f else None
def _ze_ss(n): return os.path.join(DATA_ROOT, "zepto_56001", "breakfast-sauces", f"breakfast-sauces_{n}.html") if n else None
def _ss(bl, ins, ze):
    return {"category": "sauces-spreads", "blinkit_dir": _bl_ss(bl), "instamart_dir": _in_ss(ins), "zepto_file": _ze_ss(ze)}

# --- GENERIC per-subcat paths (2026-07-24 FMCG batch) — platforms diverge per subcat, so give explicit
#     tuple paths from each platform root. bl/ins = dir components, ze = file components. None = platform skip. ---
_BLR = os.path.join(DATA_ROOT, "Blinkit_raw_responses_560001", "raw_responsessssssss")
_INR = os.path.join(DATA_ROOT, "Instamart_raw_responses_560001", "raw_responses")
_ZER = os.path.join(DATA_ROOT, "zepto_56001")
def _gen(cat, bl, ins, ze):
    return {"category": cat,
            "blinkit_dir":   os.path.join(_BLR, *bl) if bl else None,
            "instamart_dir": os.path.join(_INR, *ins) if ins else None,
            "zepto_file":    os.path.join(_ZER, *ze) if ze else None}

# Subcategories of Cold Drinks & Juices (folder names aligned across platforms;
# None = that platform doesn't have this subcategory → extractor yields empty, pipeline uses fewer platforms).
# The 14 REAL product buckets. Merchandising/overlap shelves are deliberately EXCLUDED (they'd double-count
# products already here): premium, top-picks, gift-packs, party-packs, chilled, regional-favourites,
# zepto-cafe, fresh-juices, non-alcoholic, zero-sugar-drinks, diet-soft-drinks. (Decision D-029.)
CONFIG = {
    "soft-drinks":          _cd("soft-drinks",        "soft-drinks",             "soft-drinks"),
    "energy-drinks":        _cd("energy-drinks",       "energy-drinks",           "energy-drink"),
    "fruit-juices":         _cd("fruit-juices",        "juices-and-fruit-drinks", "fruit-juices-drinks"),
    "cold-coffee-iced-tea": _cd("cold-coffee-ice-tea", "cold-coffee",             "cold-coffee-iced-tea"),
    "soda-mixers":          _cd("soda-mixers",         "soda-and-mixers",         "soda-mixers"),
    "hydration-drinks":     _cd("hydration-drinks",    "hydration",               "hydration-drinks"),
    "water-ice-cubes":      _cd("water-ice-cubes",     "water-and-ice-cubes",     "water"),
    "mango-drinks":         _cd("mango-drinks",        "mango-drinks",            None),
    "coconut-water":        _cd("coconut-water",       "coconut-water",           None),
    "instant-drink-mixes":  _cd(None,                  "instant-drink-mixes",     "instant-drink-mixes"),
    # --- added to complete the category (D-029) ---
    "milk-based-drinks":    _cd(None,                  "milk-based-drinks",       "milk-based-drinks"),
    "kombucha-iced-tea":    _cd(None,                  "ice-tea-kombucha",        "kombucha"),
    "concentrates-syrups":  _cd("concentrates-syrups", None,                      None),
    "plant-milk":           _cd("soy-milk-more",       None,                      "vegan-drinks"),
    # --- BISCUITS category (2026-07-10/11) — full category, same recipe as drinks ---
    "cookies":              _bis("cookies",            "cookies",                 "cookies"),
    "cream-biscuits":       _bis("cream-biscuits",     "cream-biscuits",          "creamfills"),
    "glucose-marie":        _bis("glucose-marie",      "marie-digestive",         "glucose-marie"),
    "digestive-biscuits":   _bis("healthy-digestive",  "marie-digestive",         "digestives"),
    "rusks-wafers":         _bis("rusks-wafers",       "rusk",                    "rusk-khari"),
    "crackers-salted":      _bis("sweet-salty",        "salted-plain",            "crackers"),
    # --- CHIPS & NAMKEEN (2026-07-11) — Instamart combined folder for all ---
    "chips-wafers":         _chip("chips-wafers",      "chips-and-namkeens",      "chips-crisps"),
    "namkeens":             _chip("namkeen-snacks",    "chips-and-namkeens",      "namkeens"),
    "nachos":               _chip("nachos",            "chips-and-namkeens",      "nachos"),
    "popcorn":              _chip("popcorn",           "chips-and-namkeens",      "popcorn"),
    # --- CHOCOLATES & SWEETS (2026-07-13) — real buckets only; overlaps excluded ---
    "chocolates":           _choc("chocolates",        "chocolates",              "chocolates"),
    "dark-chocolates":      _choc(None,                None,                      "dark-chocolates"),
    "candies-gum-mints":    _choc("candies-gum",       None,                      "candies-gums-mints"),
    "indian-sweets":        _choc("indian-sweets",     "sweet-corner",            "indian-mithai"),
    "energy-bars":          _choc("energy-bars",       None,                      None),
    # --- TEA, COFFEE & MILK DRINKS (2026-07-13) — 12 real buckets; powders ₹/100g, RTD ₹/litre (per-subcat units) ---
    "tea":                  _tc("tea",                 "tea",                     "tea"),
    "coffee":               _tc("coffee",              "instant-coffee",          "coffee"),
    "green-herbal-tea":     _tc("green-tea",           "green-herbal-tea",        "green-herbal-tea"),
    "herbal-infusion":      _tc("herbal-infusion",     None,                      None),
    "filter-ground-coffee": _tc(None,                  "filter-ground-coffee",    None),
    "drink-mixes":          _tc(None,                  "drink-mixes",             "drink-mixes"),
    "premixes":             _tc("bags-premixes",       "premixes",                None),
    "adult-nutrition":      _tc(None,                  "adult-nutrition",         "adult-nutrition"),
    # kids-nutrition DROPPED — only on Zepto, and that scrape page is empty (0 products) → no data anywhere (2026-07-13)
    "hot-chocolate":        _tc("hot-chocolate",       None,                      None),
    "cold-coffee-iced-tea-rtd": _tc("cold-coffee-ice-tea", "cold-coffee",         "cold-coffee-iced-tea"),
    "milk-drinks":          _tc("milk-drinks",         "milkshake-smoothie",      None),
    # --- OIL & GHEE (2026-07-16) — simple staples pilot; dirs are LISTS (apps split by type) ---
    "cooking-oil": _og(["oil"],
                       ["blended-oils", "cold-pressed", "cold-pressed-oils", "mustard-oils", "olive-oils",
                        "rice-bran-oils", "soyabean-oils", "sunflower-oils", "sunflower-other-oils"],
                       ["oil", "olive-cold-press-oil"]),
    "ghee":        _og(["cow-ghee", "desi-ghee"], ["ghee"], ["ghee"]),
    # --- DAIRY (2026-07-16) — familiar everyday core; dirs are LISTS ---
    "milk":          _dy(["milk"], ["milk"], ["milk"]),
    "paneer":        _dy(["paneer-tofu"], ["paneer-and-tofu"], ["paneer-cream"]),
    "curd-yogurt":   _dy(["curd-yogurt"], ["curd-and-yogurts"], ["curd-probiotic-drink", "yogurts-dahi"]),
    "cheese-butter": _dy(["cheese-butter"], ["butter", "cheese"], ["butter", "cheese"]),
    # --- INSTANT-FOOD (new-category onboarding test, 2026-07-21) ---
    "noodles":       _if("noodles", "noodles-pasta-vermicelli", "noodles-vermicelli"),
    # --- SAUCES & SPREADS (2026-07-24, FMCG batch rollout — SMALL batch pilot) ---
    "tomato-ketchup": _ss("tomato-ketchup", "tomato-ketchup", "ketchup-sauces"),
    "jam-spreads":    _ss("jam-spreads",    "jams",            "honey-spreads"),
    # --- FMCG batch small-batch subcats 3-10 (2026-07-24) ---
    "peanut-butter":   _gen("sauces-spreads",    ("sauces-spreads","peanut-butter"),        ("grocery-kitchen","cereals-and-breakfast","peanut-butters"), ("breakfast-sauces","breakfast-sauces_peanut-butter.html")),
    "dates":           _gen("dry-fruits-cereals",("dry-fruits-cereals","dates"),            ("snacks-drinks","dry-fruits-and-seeds-mix","dates"),          ("breakfast-sauces","breakfast-sauces_dates-seeds.html")),
    "corn-flakes":     _gen("dry-fruits-cereals",("dry-fruits-cereals","corn-flakes-kids-cereals"), ("grocery-kitchen","cereals-and-breakfast","flakes"),   ("breakfast-sauces","breakfast-sauces_breakfast-cereals.html")),
    "muesli-granola":  _gen("dry-fruits-cereals",("dry-fruits-cereals","muesli-granola"),   ("grocery-kitchen","cereals-and-breakfast","muesli-granola"), ("breakfast-sauces","breakfast-sauces_muesli-oats.html")),
    "atta":            _gen("atta-rice-dal",     ("atta-rice-dal","atta"),                  ("grocery-kitchen","atta-rice-and-dal","atta"),               ("atta-rice-oil-dals","atta-rice-oil-dals_atta.html")),
    "rice":            _gen("atta-rice-dal",     ("atta-rice-dal","rice"),                  ("grocery-kitchen","atta-rice-and-dal","rice"),               ("atta-rice-oil-dals","atta-rice-oil-dals_rice-more.html")),
    "ice-cream-tubs":  _gen("ice-creams",        ("ice-creams-more","tubs"),                None,                                                         ("ice-creams-more","ice-creams-more_tubs.html")),
    "ice-cream-cones": _gen("ice-creams",        ("ice-creams-more","cones"),               ("snacks-drinks","ice-creams-and-frozen-desserts","cones"),   ("ice-creams-more","ice-creams-more_cones.html")),
}

def cfg():
    t = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
    if t not in CONFIG:
        raise SystemExit(f"Unknown subcategory '{t}'. Known: {list(CONFIG)}")
    return t, CONFIG[t]

def out_dir(target):
    # garuda-intel/<category>/<subcategory>/  → each category is its own folder
    cat = CONFIG.get(target, {}).get("category", "misc")
    d = os.path.join(ROOT, "garuda-intel", cat, target)
    os.makedirs(d, exist_ok=True)
    return d

#!/usr/bin/env python3
"""
Garuda · veda loader — the bridge that PLUGS the .py code into garuda-veda.
The code reads its knowledge (brand aliases, variant rules) FROM garuda-veda/data/
so veda is the SINGLE SOURCE OF TRUTH (no knowledge hardcoded in the .py).
When veda learns (updates these files), the code auto-uses it next run.
Graceful fallback to built-in defaults if a veda file is missing.
"""
import os, json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(ROOT, "garuda-veda", "data")

_DEFAULT_BRAND_ALIASES = {
    "thumsup": "thums up", "thums-up": "thums up",
    "coca cola": "coca-cola", "coca-cola": "coca-cola", "coke": "coca-cola",
}
_DEFAULT_VARIANT = {
    "price_disagree_ratio": 1.35,
    "flavours": ["lemon","lime","mango","orange","masala","jeera","ginger",
                 "cranberry","apple","guava","pomegranate"],
    "zerosugar_tokens": ["zero","sugarfree"],
    "zerosugar_phrases": ["no sugar","sugar free","zero sugar"],
    "diet_tokens": ["diet"], "light_tokens": ["light","lite"],
}

def _load(name, default):
    p = os.path.join(DATA, name)
    if os.path.exists(p):
        try:
            d = json.load(open(p))
            d.pop("_note", None)
            return d
        except Exception:
            return default
    return default

def brand_aliases():
    return _load("brand-aliases.json", dict(_DEFAULT_BRAND_ALIASES))

def variant_config():
    cfg = dict(_DEFAULT_VARIANT)
    cfg.update(_load("variant-config.json", {}))
    return cfg

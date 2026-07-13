#!/usr/bin/env python3
"""
Narada · Field CENSUS — discover EVERY micro-signal in the raw data (read-only).
Scans all three platforms' raw product objects for the cold-drinks-juices category and
reports, per platform, every field + fill-rate + a sample value. This is the menu we pick
IDENTITY vs INTELLIGENCE signals from. No guessing — data-driven.

Out: narada-intel/_census/field_census.md
"""
import json, glob, os, re
from collections import defaultdict
import subcategories as SC

ROOT = SC.ROOT
OUT = os.path.join(ROOT, "narada-intel", "_census"); os.makedirs(OUT, exist_ok=True)

def short(v):
    s = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    s = s.replace("\n", " ")
    return (s[:57] + "…") if len(s) > 58 else s

def flatten(d):
    """top-level keys + one level into nested dict containers."""
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            for k2, v2 in v.items():
                out[f"{k}.{k2}"] = v2
        else:
            out[k] = v
    return out

def census(name, products):
    fields = defaultdict(lambda: {"fill": 0, "sample": None})
    n = 0
    for p in products:
        n += 1
        for k, v in flatten(p).items():
            filled = v not in (None, "", [], {}, "null")
            if filled:
                fields[k]["fill"] += 1
                if fields[k]["sample"] is None:
                    fields[k]["sample"] = short(v)
    rows = sorted(fields.items(), key=lambda kv: -kv[1]["fill"])
    return n, rows

# ---- blinkit: snippets[].data ----
def blinkit_products():
    for fp in glob.glob(os.path.join(ROOT, "narada-data", "Blinkit_raw_responses_560001",
                                     "raw_responsessssssss", "drinks-juices", "*", "page_*.json")):
        try: d = json.load(open(fp))
        except: continue
        for s in d.get("response", {}).get("snippets", []):
            data = s.get("data")
            if isinstance(data, dict) and data.get("product_id"):
                yield data

# ---- instamart: skuId + displayName + price dicts ----
def insta_products():
    def it(o):
        if isinstance(o, dict):
            if o.get("skuId") and o.get("displayName") and isinstance(o.get("price"), dict):
                yield o
            for v in o.values(): yield from it(v)
        elif isinstance(o, list):
            for v in o: yield from it(v)
    for fp in glob.glob(os.path.join(ROOT, "narada-data", "Instamart_raw_responses_560001",
                                     "raw_responses", "snacks-drinks", "cold-drinks-and-juices", "*", "page_*.json")):
        try: d = json.load(open(fp))
        except: continue
        yield from it(d)

# ---- zepto: baseProductId enclosing objects (HTML-embedded JSON) ----
def _enc(s, pos):
    i = s.rfind("{", 0, pos); depth = 0
    if i < 0: return None
    for j in range(i, min(len(s), i + 20000)):
        if s[j] == "{": depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0: return s[i:j+1]
    return None
def zepto_products():
    for fp in glob.glob(os.path.join(ROOT, "narada-data", "zepto_56001", "cold-drinks-juices", "*.html")):
        txt = open(fp, encoding="utf-8", errors="ignore").read().replace('\\"', '"')
        seen = set()
        for m in re.finditer(r'"baseProductId"', txt):
            obj = _enc(txt, m.start())
            if not obj: continue
            try: d = json.loads(obj)
            except: continue
            if "sellingPrice" not in d and "discountedSellingPrice" not in d: continue
            sid = str(d.get("id") or d.get("baseProductId"))
            if sid in seen: continue
            seen.add(sid)
            yield d

md = ["# Narada · Raw-data Field Census", "",
      "Every field the scrape carries, per platform, with fill-rate + sample.",
      "Pick IDENTITY (🧬 match on it) vs INTELLIGENCE (📊 the answer) from this menu.", ""]
for name, gen in [("BLINKIT", blinkit_products), ("INSTAMART", insta_products), ("ZEPTO", zepto_products)]:
    n, rows = census(name, gen())
    md.append(f"## {name}  ({n} products scanned)\n")
    md.append("| field | fill | sample |")
    md.append("|---|---:|---|")
    for k, info in rows:
        pct = f"{info['fill']*100//max(n,1)}%"
        md.append(f"| `{k}` | {pct} | {info['sample'] or ''} |")
    md.append("")
    print(f"{name:10} {n:4} products · {len(rows)} distinct fields")

open(os.path.join(OUT, "field_census.md"), "w").write("\n".join(md))
print("→ narada-intel/_census/field_census.md")

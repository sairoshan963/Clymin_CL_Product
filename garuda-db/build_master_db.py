#!/usr/bin/env python3
"""
Garuda master DB — BUILD step (no database needed) — DIMENSIONAL model.

Reads mapped + normalized JSON across ALL subcategories, mints LST listing ids,
attaches each product's SEGMENT (rival type, reconstructed from the use-case
grouping), and writes 8 CSVs the loader COPYs into Postgres:

  dimensions : categories.csv brands.csv segments.csv platforms.csv snapshots.csv
  core       : products.csv listings.csv observations.csv   (with integer FK ids)

Source of truth stays the JSON in garuda-intel/. LST ids persist in
garuda-intel/listing_catalog.json; CLY ids come from the matcher as-is.

Run:  python3 build_master_db.py
"""
import json, os, csv, glob, sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
OUT = os.path.join(os.path.dirname(__file__), "data")
LST_CATALOG = os.path.join(INTEL, "listing_catalog.json")
sys.path.insert(0, os.path.join(ROOT, "garuda", "src"))

SNAPSHOT_DATE = os.environ.get("GARUDA_SNAPSHOT_DATE", "2026-06-29")
CITY = "Bangalore"
PLATFORM_CODE = {"blinkit": "BL", "instamart": "IN", "zepto": "ZE"}
CATEGORIES = ["cold-drinks-juices", "biscuits", "chips-namkeen", "chocolates", "tea-coffee"]
EXTRA_MIN_SIM = 0.5   # an 'extra' listing is kept only if its name is this similar to the product


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def core_name(display_name):
    """product name only — drop the ' · <size>' suffix, lowercase, squeeze spaces."""
    import re
    s = re.sub(r"\s*·.*$", "", display_name or "").lower()
    return re.sub(r"\s+", " ", s).strip()


def name_sim(a, b):
    """0..1 similarity between two listing/product names (for resolving ownership)."""
    from difflib import SequenceMatcher
    a, b = (a or "").lower(), (b or "").lower()
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def sugar_bucket(sugar, name=""):
    s = (sugar or "").lower()
    b = "sugar-free" if s in ("zero", "diet", "light") else "regular"
    n = (name or "").lower()
    if any(k in n for k in ("no added sugar", "no sugar", "unsweetened", "without sugar",
                            "sugar free", "sugar-free", "zero sugar")):
        b = "sugar-free"
    return b


def build_segment_lookup():
    """Reconstruct segment type from uc_common's grouping joined to the verified
    _segments_*.json files. Returns lookups at 3 granularities (exact → looser) so
    out-of-stock products (absent from the in-stock-only grouping) can still inherit a
    segment from the same brand+flavour. Each level picks the most common type on a tie."""
    import uc_common as U
    from collections import Counter, defaultdict
    exact, mid, loose = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for cat in CATEGORIES:
        catdir = os.path.join(INTEL, cat)
        seg = {}
        for f in glob.glob(os.path.join(catdir, "_segments_*.json")):
            for e in (load(f) or []):
                seg[e["id"]] = e.get("type")
        try:
            res = U.load_all(cat)
        except Exception as e:
            print(f"  [segment] skipped {cat}: {e}")
            continue
        for p in res["products"]:
            stype = seg.get(p.get("seg_key")) or seg.get(p["cly_id"])   # content seg_key (new) or legacy ALL-N
            if not stype or stype == "exclude":
                continue
            b = (p["brand"] or "").lower()
            exact[(p["subcategory"], b, p["flavour"], p["sugar"], p["pack_size"], p["pack_count"])][stype] += 1
            mid[(p["subcategory"], b, p["flavour"], p["sugar"])][stype] += 1
            loose[(p["subcategory"], b, p["flavour"])][stype] += 1
    top = lambda d: {k: c.most_common(1)[0][0] for k, c in d.items()}
    return top(exact), top(mid), top(loose)


def build_veda_csvs(w):
    """Mirror the veda dictionary (garuda-veda/*.json) into reference CSVs. Files stay the source."""
    VD = os.path.join(ROOT, "garuda-veda")
    vc = load(os.path.join(VD, "data", "variant-config.json")) or {}
    w("veda_flavours.csv", [{"flavour": f} for f in vc.get("flavours", [])], ["flavour"])
    w("veda_forms.csv", [{"form": ("glass" if f == "glass bottle" else f)} for f in vc.get("forms", [])], ["form"])
    ax = (load(os.path.join(VD, "data", "formulation-axis.json")) or {}).get("axes", {})
    w("veda_add_ins.csv",
      [{"token": t, "axis": axis} for axis, toks in ax.items() for t in toks], ["token", "axis"])
    w("veda_flavour_synonyms.csv",
      [{"synonym": s, "flavour": f} for s, f in (vc.get("flavour_synonyms") or {}).items()],
      ["synonym", "flavour"])
    sugar = ([("zero", t) for t in vc.get("zerosugar_tokens", []) + vc.get("zerosugar_phrases", [])]
             + [("diet", t) for t in vc.get("diet_tokens", [])]
             + [("light", t) for t in vc.get("light_tokens", [])])
    w("veda_sugar_tokens.csv", [{"token": t, "sugar_class": c} for c, t in sugar], ["token", "sugar_class"])
    aliases = load(os.path.join(VD, "data", "brand-aliases.json")) or {}
    w("veda_brand_aliases.csv",
      [{"alias": a, "canonical_brand": b} for a, b in aliases.items() if not a.startswith("_")],
      ["alias", "canonical_brand"])
    fam = (load(os.path.join(VD, "segment_families.json")) or {}).get("families", {})
    w("veda_segment_families.csv",
      [{"segment_type": s, "family": f} for s, f in fam.items()], ["segment_type", "family"])
    cats = (load(os.path.join(VD, "usecase-config.json")) or {}).get("categories", {})
    w("veda_category_config.csv",
      [{"category": c, "benchmark_unit": v.get("benchmark_unit"), "unit_mult": v.get("unit_mult")}
       for c, v in cats.items()], ["category", "benchmark_unit", "unit_mult"])
    print(f"veda: {len(vc.get('flavours',[]))} flavours · {len(aliases)-1} brand aliases · {len(fam)} segment families")


def load_listing_catalog():
    return load(LST_CATALOG) or {"next": {"BL": 1, "IN": 1, "ZE": 1}, "map": {}}


def mint_lst(cat, platform, source_id, pincode):
    code = PLATFORM_CODE.get(platform)
    if not code:
        return None
    key = f"{platform}|{source_id}|{pincode}"
    if key in cat["map"]:
        return cat["map"][key]
    n = cat["next"][code]
    lst = f"LST-{code}-{n:06d}"
    cat["map"][key] = lst
    cat["next"][code] = n + 1
    return lst


def status_of(master, shown):
    items = [(p, str(e["source_id"])) for p, e in master["matches"].items()]
    if master.get("n_platforms", 0) == 1:
        return "single"
    if all(it in shown for it in items):
        return "matched"
    if "prices disagree" in (master.get("flag_reason") or ""):
        return "unsure"
    return "held"


class Dim:
    """assigns a stable integer id to each distinct key, in insertion order."""
    def __init__(self):
        self.ids, self.rows = {}, []
    def get(self, key, row):
        if key not in self.ids:
            self.ids[key] = len(self.ids) + 1
            self.rows.append({"id": self.ids[key], **row})
        return self.ids[key]


def main():
    os.makedirs(OUT, exist_ok=True)
    lstcat = load_listing_catalog()
    print("reconstructing segments from the use-case grouping ...")
    seg_exact, seg_mid, seg_loose = build_segment_lookup()
    print(f"  segment lookup keys: {len(seg_exact)} exact / {len(seg_mid)} mid / {len(seg_loose)} loose")

    d_cat, d_brand, d_seg, d_plat, d_snap = Dim(), Dim(), Dim(), Dim(), Dim()
    for p, code in PLATFORM_CODE.items():           # seed platforms deterministically
        d_plat.get(p, {"platform": p, "code": code})

    # ---- Phase A: gather every master + every physical-listing CLAIM (no dedup yet) ----
    prod_meta = {}                        # cly -> product attrs
    prod_src = defaultdict(list)          # cly -> [{status, flag_reason}] (may be >1 across subcats)
    claims = defaultdict(list)            # (platform, sid, pincode) -> [{cly, price, mrp, in_stock, image, lname}]
    seen_subcats = defaultdict(set)       # (platform, sid, pincode) -> {subcategories it was listed under}
                                          # (a listing cross-shelved in many folders keeps that tag; we don't drop the signal)
    dropped_extras = []                   # over-grouped 'extra' listings removed (name ≠ product)
    mem2cly = {}                          # certified match member (platform, sid) -> its master cly
    cert_groups = []                      # certified _shown_groups (member-key lists) — link masters that are one product

    for mf in sorted(glob.glob(os.path.join(INTEL, "*", "*", "mapped.json"))):
        subdir = os.path.dirname(mf)
        subcategory = os.path.basename(subdir)
        category = os.path.basename(os.path.dirname(subdir))
        masters = load(mf) or []
        if not masters:
            continue
        norm = {(r["platform"], str(r["source_id"])): r
                for r in (load(os.path.join(subdir, "normalized.json")) or [])}
        shown = set()
        for g in (load(os.path.join(subdir, "_shown_groups.json")) or []):
            gk = [(p, str(sid)) for p, sid in g]
            for k in gk:
                shown.add(k)
            if len(gk) > 1:
                cert_groups.append(gk)      # a certified cross-app match — its masters are ONE product
        d_cat.get((category, subcategory), {"category": category, "subcategory": subcategory})  # seed all subcats

        for m in masters:
            cly = m["master_id"]
            prod_src[cly].append({"status": status_of(m, shown), "flag_reason": m.get("flag_reason") or ""})
            if cly not in prod_meta:
                rep = {}
                for p, e in m["matches"].items():
                    rep = norm.get((p, str(e["source_id"]))) or {}
                    if rep:
                        break
                brand = m.get("brand", "") or ""
                flavour = rep.get("flavour") or "regular"
                sbucket = sugar_bucket(rep.get("sugar"), m.get("display_name"))
                pack_size = (m.get("qty_ml_or_g") or 0) * (m.get("pack_count") or 1)
                bl = brand.lower(); pc = m.get("pack_count") or 1
                stype = (seg_exact.get((subcategory, bl, flavour, sbucket, pack_size, pc))
                         or seg_mid.get((subcategory, bl, flavour, sbucket))
                         or seg_loose.get((subcategory, bl, flavour)))
                prod_meta[cly] = dict(
                    cly_id=cly, display_name=m.get("display_name", ""),
                    category=category, subcategory=subcategory, brand=brand,
                    segment_type=(stype if stype and stype != "exclude" else ""),
                    variant=m.get("variant", ""), flavour=rep.get("flavour", ""),
                    sugar=rep.get("sugar", ""), add_in=rep.get("add_in", ""), form=rep.get("form", ""),
                    measure=("g" if (rep.get("qty_unit") or "").lower() in ("g","gm","gram","grams","kg")
                             else "ml" if (rep.get("qty_unit") or "").lower() in ("ml","l","ltr","litre","liter") else ""),
                    qty_ml_or_g=m.get("qty_ml_or_g", ""), pack_count=m.get("pack_count", ""),
                    confidence=m.get("confidence", ""), review_status=m.get("review_status", ""),
                    flag_reason=m.get("flag_reason", ""))
            entries = [(p, e, True) for p, e in m["matches"].items()]         # primary matches: always
            for p, e in m["matches"].items():
                if (p, str(e["source_id"])) in shown:
                    mem2cly[(p, str(e["source_id"]))] = cly    # certified member → this master
            for ex in m.get("extras", []):
                if ex.get("platform") and ex.get("source_id"):
                    entries.append((ex["platform"], ex, False))                # extras: name-gated below
            for platform, e, is_match in entries:
                if platform not in PLATFORM_CODE:
                    continue
                sid = str(e["source_id"])
                rec = norm.get((platform, sid), {})
                lname = rec.get("norm_name") or rec.get("name") or m.get("display_name", "")
                # An 'extra' is a secondary card the matcher lumped under this master. If it's a DIFFERENT
                # core product-name (a different SKU — e.g. 11 other Cornitos flavours appended to the
                # Tikka-Masala master), DON'T bundle it under this master (that over-grouping was what put
                # ~138 products into `held`) and DON'T drop it (264 of them have no other master → real
                # data loss). Instead give it its OWN product; Phase B's identity-merge then re-unites
                # cross-app same-flavour extras into a proper matched product. No loss, no over-grouping.
                # NEVER split a listing that is a CERTIFIED match member — it belongs to a real cross-app
                # match; orphaning it into its own product breaks that match (regression found on cherry
                # coke, real activ, monster, b natural…). Only genuinely non-certified extras get split.
                claim_cly = cly
                if not is_match and (platform, sid) not in shown and core_name(lname) != core_name(m.get("display_name", "")):
                    claim_cly = f"X|{platform}|{sid}"
                    if claim_cly not in prod_meta:
                        xflav = rec.get("flavour") or "regular"
                        xsb = sugar_bucket(rec.get("sugar"), rec.get("name"))
                        xbl = (rec.get("norm_brand") or rec.get("brand") or "").lower()
                        xps = (rec.get("qty_ml_or_g") or 0) * (rec.get("pack_count") or 1)
                        xst = (seg_exact.get((subcategory, xbl, xflav, xsb, xps, rec.get("pack_count") or 1))
                               or seg_mid.get((subcategory, xbl, xflav, xsb))
                               or seg_loose.get((subcategory, xbl, xflav)))
                        xu = (rec.get("qty_unit") or "").lower()
                        prod_meta[claim_cly] = dict(
                            cly_id=claim_cly, display_name=rec.get("name") or lname,
                            category=category, subcategory=subcategory,
                            brand=rec.get("norm_brand") or rec.get("brand") or "",
                            segment_type=(xst if xst and xst != "exclude" else ""), variant="",
                            flavour=rec.get("flavour", ""), sugar=rec.get("sugar", ""),
                            add_in=rec.get("add_in", ""), form=rec.get("form", ""),
                            measure=("g" if xu in ("g","gm","gram","grams","kg")
                                     else "ml" if xu in ("ml","l","ltr","litre","liter") else ""),
                            qty_ml_or_g=rec.get("qty_ml_or_g", ""), pack_count=rec.get("pack_count") or 1,
                            confidence="", review_status="split-from-extra", flag_reason="")
                        prod_src[claim_cly].append({"status": "single", "flag_reason": ""})
                    dropped_extras.append(dict(platform=platform, source_id=sid, listing_name=lname,
                                               from_product=m.get("display_name", ""), score=0.0))
                pincode = rec.get("pincode") or "560001"
                seen_subcats[(platform, sid, pincode)].add(subcategory)   # tag every folder this listing appeared in
                claims[(platform, sid, pincode)].append(dict(
                    cly=claim_cly, price=e.get("price", ""), mrp=e.get("mrp", ""),
                    in_stock=e.get("in_stock", ""), image=rec.get("image_url", ""), lname=lname,
                    # is this listing part of a CERTIFIED cross-app match in this master? (must win over name tiebreak)
                    certified=(is_match and (platform, sid) in shown)))

    # ---- Phase B: merge same-identity + same-name products across subcategories (Blocker 2) ----
    def ident(c):
        p = prod_meta[c]
        return (p["brand"].lower(), core_name(p["display_name"]), p["qty_ml_or_g"],
                p["pack_count"], p["flavour"])
    # union-find over clys: (a) identity key, (b) certified _shown_groups membership — BUT a merge is
    # REFUSED if it would put two different-named SKUs on the SAME platform (that over-grouping is what
    # bundled 12 nacho flavours into one held blob via a generic listing). Guard keeps merges clean.
    mnames = defaultdict(lambda: defaultdict(set))       # cly -> platform -> {core listing-names}
    for (pf, sid, pin), cand in claims.items():
        for c in cand:
            mnames[c["cly"]][pf].add(core_name(c["lname"]))
    parent = {c: c for c in prod_meta}
    rootnames = {c: {p: set(s) for p, s in mnames.get(c, {}).items()} for c in prod_meta}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b, guard):
        ra, rb = find(a), find(b)
        if ra == rb:
            return True
        if guard:   # refuse if the merged product would own 2+ different names on any one platform
            for p in set(rootnames[ra]) | set(rootnames[rb]):
                if len(rootnames[ra].get(p, set()) | rootnames[rb].get(p, set())) > 1:
                    return False
        keep, drop = min(ra, rb), max(ra, rb)
        parent[drop] = keep
        for p, s in rootnames[drop].items():
            rootnames[keep].setdefault(p, set()).update(s)
        return True
    groups_by_ident = defaultdict(list)
    for c in prod_meta:
        groups_by_ident[ident(c)].append(c)
    for cl in groups_by_ident.values():                  # (a) same brand+name+size+pack+flavour → same product
        for c in cl[1:]:
            union(cl[0], c, guard=False)
    cert_merges = cert_blocked = 0
    for g in cert_groups:                                # (b) certified cross-app match → merge ONLY if clean
        clys = [mem2cly[k] for k in g if k in mem2cly and mem2cly[k] in parent]
        for c in clys[1:]:
            if find(clys[0]) == find(c):
                continue
            if union(clys[0], c, guard=True):
                cert_merges += 1
            else:
                cert_blocked += 1
    remap = {c: find(c) for c in prod_meta}
    merged = sum(1 for c in prod_meta if remap[c] != c)
    members = defaultdict(list)                          # canonical cly -> all clys merged into it
    for c in prod_meta:
        members[remap[c]].append(c)

    # ---- Phase C: resolve each physical listing to ONE product by NAME match (Blocker 1) ----
    resolved, conflicts = {}, []
    for key, cand in claims.items():
        for c in cand:
            c["canon"] = remap[c["cly"]]
        canons = {c["canon"] for c in cand}
        if len(canons) == 1:
            win = cand[0]
        else:
            # CERTIFIED matches win over the name tiebreak — never pull a listing OUT of a certified
            # cross-app match to satisfy a name similarity (that split ~57 real matches into singles).
            certified = [c for c in cand if c.get("certified")]
            pool = certified if len({c["canon"] for c in certified}) == 1 and certified else cand
            if len({c["canon"] for c in pool}) == 1:
                win = pool[0]
            else:                   # genuinely different products claim the listing → name match + LOG
                win = max(pool, key=lambda c: name_sim(c["lname"], prod_meta[c["canon"]]["display_name"]))
            conflicts.append(dict(platform=key[0], source_id=key[1], pincode=key[2],
                                  listing_name=win["lname"], winner=win["canon"],
                                  winner_name=prod_meta[win["canon"]]["display_name"],
                                  losers="|".join(sorted({prod_meta[cc]["display_name"]
                                                          for cc in canons if cc != win["canon"]})),
                                  score=round(name_sim(win["lname"], prod_meta[win["canon"]]["display_name"]), 2)))
        resolved[key] = dict(cly=win["canon"], orig=win["cly"], price=win["price"], mrp=win["mrp"],
                             in_stock=win["in_stock"], image=win["image"], lname=win["lname"])

    # ---- Phase C2: RE-CLUSTER over-grouped products by flavour (recover buried matches) ----
    # A product owning 2+ different core-names on ONE platform is an over-grouped BLOB (e.g. one "Cornitos"
    # holding 12 flavours). Instead of quarantining the whole blob to `held`, split its listings by core
    # product-name so each flavour becomes its own product — one that spans 2+ apps is a real MATCH. This
    # is the algorithmic recovery verified by the 318-agent adversarial review (recovers ~105 real matches).
    # Certified cross-wording matches (e.g. "Vietnamese Latte" ≡ "Vietnamese Cold Coffee") are kept together.
    # word-SET of the core name: order-independent (so "biscuit chatpata spicy" == "chatpata spicy biscuit")
    # but SIZE/PACK-sensitive (digits, ml/g, "pack" kept) so different sizes/multipacks stay DISTINCT products
    # (precision-first — the review's skeptic rejected size-ambiguous multipack merges like 7UP/Schweppes).
    STOP = {"of", "combo", "the", "with", "and", "&", "a"}
    def wset(lname):
        return frozenset(t for t in core_name(lname).split() if t and t not in STOP)
    def nkey(k):
        return wset(resolved[k]["lname"])
    tmp_core = defaultdict(lambda: defaultdict(set))
    for key, r in resolved.items():
        tmp_core[r["cly"]][key[0]].add(nkey(key))
    blobs = [c for c, pc in tmp_core.items() if any(len(n) > 1 for n in pc.values())]
    reclustered = 0
    for canon in blobs:
        ks = [key for key, r in resolved.items() if r["cly"] == canon]
        comps = defaultdict(list)                       # split by name word-set → each distinct product
        for k in ks:
            comps[nkey(k)].append(k)
        if len(comps) <= 1:
            continue                                    # one product but same-name dup on a platform → leave (held)
        for n, cks in enumerate(sorted(comps.values(), key=len, reverse=True)):
            if n == 0:
                newc = canon                            # largest cluster keeps the canonical id
            else:                                       # others get a FRESH id (min-orig collides when the
                newc = f"{canon}~{n}"                   # matcher wrongly certified a stray listing into the blob)
                rep = min(resolved[k]["orig"] for k in cks)
                base = dict(prod_meta.get(rep) or prod_meta[canon])
                base["cly_id"] = newc
                base["display_name"] = resolved[cks[0]]["lname"].title()
                base["review_status"] = "recluster-split"
                prod_meta[newc] = base
            for k in cks:
                resolved[k]["cly"] = newc
        reclustered += 1
    # rebuild the merge membership from the FINAL listing ownership (drives status + segment inheritance)
    members = defaultdict(set)
    for key, r in resolved.items():
        members[r["cly"]].add(r["orig"])
    members = {c: list(s) for c, s in members.items()}

    # product status from its FINAL owned listings (single / matched / unsure / held)
    owned = defaultdict(list)
    plat_core = defaultdict(lambda: defaultdict(set))     # cly -> platform -> {name word-sets}
    for key, r in resolved.items():
        owned[r["cly"]].append(key[0])
        plat_core[r["cly"]][key[0]].add(nkey(key))
    # SAFETY NET: a product owning 2+ genuinely-different listings (distinct word-sets) on ONE platform is
    # over-grouped (different SKUs bundled) → quarantine to 'held'. Word-ORDER variants of the same product
    # share a word-set and are NOT flagged (they are the same product, correctly matched).
    overgrouped = {c for c, pc in plat_core.items() if any(len(n) > 1 for n in pc.values())}

    def prod_status(canon):
        if canon in overgrouped:
            return "held"
        if len({*owned.get(canon, [])}) <= 1:
            return "single"
        srcs = [s for c in members[canon] for s in prod_src.get(c, [])]
        if any("prices disagree" in (s["flag_reason"] or "") for s in srcs):
            return "unsure"
        if any(s["status"] == "held" for s in srcs):
            return "held"
        return "matched"

    # ---- assemble products (only those owning ≥1 listing) + listings + observations ----
    products, listings, observations = {}, [], []
    seg_hit = seg_miss = 0
    for canon in sorted(owned):
        pm = prod_meta[canon]
        # a merged product inherits a segment from any sibling if the canonical lacks one
        seg_t = pm["segment_type"] or next(
            (prod_meta[c]["segment_type"] for c in members[canon] if prod_meta[c]["segment_type"]), "")
        if seg_t:
            seg_id = d_seg.get(seg_t, {"segment_type": seg_t}); seg_hit += 1
        else:
            seg_id = ""; seg_miss += 1
        products[canon] = dict(
            cly_id=canon, display_name=pm["display_name"],
            category_id=d_cat.get((pm["category"], pm["subcategory"]),
                                  {"category": pm["category"], "subcategory": pm["subcategory"]}),
            brand_id=d_brand.get(pm["brand"] or "(unknown)", {"brand": pm["brand"] or "(unknown)"}),
            segment_id=seg_id, variant=pm["variant"], flavour=pm["flavour"], sugar=pm["sugar"],
            add_in=pm["add_in"], form=pm["form"], measure=pm.get("measure", ""), qty_ml_or_g=pm["qty_ml_or_g"],
            pack_count=pm["pack_count"], confidence=pm["confidence"], review_status=pm["review_status"],
            flag_reason=("over-grouped: multiple SKUs on one platform" if canon in overgrouped
                         else pm["flag_reason"]),
            _status=prod_status(canon))
    for key, r in resolved.items():
        platform, sid, pincode = key
        lst = mint_lst(lstcat, platform, sid, pincode)
        d_snap.get((SNAPSHOT_DATE, pincode),           # seed the snapshots dimension
                   {"snapshot_date": SNAPSHOT_DATE, "pincode": pincode, "city": CITY})
        listings.append(dict(lst_id=lst, cly_id=r["cly"], platform_id=d_plat.ids[platform],
                             source_id=sid, pincode=pincode, image_url=r["image"],
                             listing_name=r["lname"], status=products[r["cly"]]["_status"],
                             seen_in_categories=" | ".join(sorted(seen_subcats.get(key, ())))))
        observations.append(dict(lst_id=lst, snapshot_date=SNAPSHOT_DATE, pincode=pincode,
                                 price=r["price"], mrp=r["mrp"], in_stock=r["in_stock"]))
    for p in products.values():
        p.pop("_status", None)

    # LOG (never silently drop): masters whose EVERY listing was lost (not merely re-clustered elsewhere)
    used_orig = {r["orig"] for r in resolved.values()}
    dropped = [dict(cly_id=c, display_name=prod_meta[c]["display_name"])
               for c in prod_meta if c not in products and c not in used_orig]
    ul, uo = listings, observations       # already 1 row per physical listing key

    def w(name, rows, fields):
        with open(os.path.join(OUT, name), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=fields); wr.writeheader()
            for r in rows:
                wr.writerow({k: ("" if r.get(k) is None else r.get(k, "")) for k in fields})

    w("categories.csv", d_cat.rows, ["id", "category", "subcategory"])
    w("brands.csv", d_brand.rows, ["id", "brand"])
    w("segments.csv", d_seg.rows, ["id", "segment_type"])
    w("platforms.csv", d_plat.rows, ["id", "platform", "code"])
    w("snapshots.csv", d_snap.rows, ["id", "snapshot_date", "pincode", "city"])
    w("products.csv", list(products.values()),
      ["cly_id", "display_name", "category_id", "brand_id", "segment_id", "variant",
       "flavour", "sugar", "add_in", "form", "measure", "qty_ml_or_g", "pack_count",
       "confidence", "review_status", "flag_reason"])
    w("listings.csv", ul, ["lst_id", "cly_id", "platform_id", "source_id", "pincode", "image_url", "listing_name", "status", "seen_in_categories"])
    w("observations.csv", uo, ["lst_id", "snapshot_date", "pincode", "price", "mrp", "in_stock"])

    # ---- Stage 1 (clean) + Stage 2 (normalized): every listing, lst_id resolved from the catalog ----
    def lst_for(r):
        return lstcat["map"].get(f"{r['platform']}|{r['source_id']}|{r.get('pincode') or '560001'}", "")

    clean_rows, norm_rows = [], []
    for cf in sorted(glob.glob(os.path.join(INTEL, "*", "*", "*_clean.json"))):
        for r in (load(cf) or []):
            clean_rows.append(dict(lst_id=lst_for(r), **{k: r.get(k) for k in
                ["platform", "source_id", "category", "subcategory", "name", "brand", "pack_text",
                 "price", "mrp", "in_stock", "image_url", "manufacturer", "net_weight_g", "pincode", "raw_ref"]}))
    NORM_FIELDS = ["platform", "source_id", "subcategory", "name", "norm_name", "brand", "norm_brand",
                   "pack_text", "qty_ml_or_g", "qty_unit", "pack_count", "is_multipack", "flavour",
                   "add_in", "sugar", "form", "net_weight_g", "manufacturer", "price", "mrp",
                   "in_stock", "card_confidence"]
    for nf in sorted(glob.glob(os.path.join(INTEL, "*", "*", "normalized.json"))):
        for r in (load(nf) or []):
            norm_rows.append(dict(lst_id=lst_for(r), **{k: r.get(k) for k in NORM_FIELDS}))

    w("clean.csv", clean_rows,
      ["lst_id", "platform", "source_id", "category", "subcategory", "name", "brand", "pack_text",
       "price", "mrp", "in_stock", "image_url", "manufacturer", "net_weight_g", "pincode", "raw_ref"])
    w("normalized.csv", norm_rows, ["lst_id"] + NORM_FIELDS)
    print(f"clean rows : {len(clean_rows)}   normalized rows : {len(norm_rows)}")

    # transparency logs — WHY listings moved / products dropped (never silent)
    w("build_conflicts.csv", conflicts,
      ["platform", "source_id", "pincode", "listing_name", "winner", "winner_name", "losers", "score"])
    w("build_dropped_products.csv", dropped, ["cly_id", "display_name"])
    w("build_dropped_extras.csv", dropped_extras,
      ["platform", "source_id", "listing_name", "from_product", "score"])

    build_veda_csvs(w)   # mirror the veda dictionary into reference CSVs

    json.dump(lstcat, open(LST_CATALOG, "w"), indent=2)

    print(f"\ncategories : {len(d_cat.rows)}   brands : {len(d_brand.rows)}   "
          f"segments : {len(d_seg.rows)}   platforms : {len(d_plat.rows)}   snapshots : {len(d_snap.rows)}")
    print(f"products   : {len(products)}   (identity-merged {merged} across subcats; "
          f"{len(conflicts)} listing conflicts resolved by name; {len(dropped_extras)} over-grouped extras removed; "
          f"{len(dropped)} products dropped-with-log; segment set on {seg_hit}, none on {seg_miss})")
    print(f"listings   : {len(ul)}")
    print(f"observations: {len(uo)}  (snapshot {SNAPSHOT_DATE})")


if __name__ == "__main__":
    main()

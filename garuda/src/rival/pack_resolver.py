#!/usr/bin/env python3
"""
Garuda · RIVAL · PACK RESOLVER — the per-UNIT truth for multipacks (2026-07-23)

WHY
  Multipacks broke rival scoring: pack structure is encoded inconsistently (units in pack_count for some,
  baked into qty for others), so per-unit size/price couldn't be trusted and 32% of the catalog got
  quarantined to 'missing-data'. But the platforms ALREADY state the pack — the `pack_text` field says
  "2 x 300 g" (count AND per-unit size, explicitly) for 71% of multipacks (measured; qty agrees 98%).
  We were leaving that platform truth on the table.

LAYERED RESOLUTION (platform truth first, inference second, AI last):
  Tier 0  single        pack_count==1, not multipack  -> unit = qty (trivially true)
  Tier 1  pack_text NxM "2 x 300 g" in pack_text       -> count + unit, EXPLICIT (platform-stated)
  Tier 1b pack_text + N  plain "300 ml" + a count       -> unit = the stated size, count from name/pack
  Tier 2  reconcile     qty + count + shelf prior       -> pick qty (per-unit) or qty/count (total) in range
  Tier 3  AI vision     (residual) read the pack PHOTO   -> it prints the pack breakdown on the label
  else    unresolved    -> stays missing-data (now a tiny honest tail)

OUTPUT  pack_units.json {cly_riv_id: {unit_size, unit_count, unit_price, is_multi, source, resolved}}
        residual.json    [products Tier 0-2 could not resolve — the Tier 3 AI work-list]

Run:  GARUDA_SUBCAT=noodles python3 garuda/src/rival/pack_resolver.py            # Tier 0-2 + write residual
      GARUDA_SUBCAT=noodles python3 garuda/src/rival/pack_resolver.py prep       # download residual pack photos + batches
      [spawn a PACK-VISION agent per batch -> verdict_<n>.json = {id:{count,unit_size,unit}}]
      GARUDA_SUBCAT=noodles python3 garuda/src/rival/pack_resolver.py ingest      # merge AI verdicts -> pack_units.json
"""
import json, os, sys, csv, re, glob, statistics, urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "noodles")
outdir = RP.rivals_dir(SUB)
work = os.path.join(outdir, "_packvision")

_NXM = re.compile(r"(\d+)\s*[xX*]\s*(\d+\.?\d*)\s*(kg|g|gm|gram|grams|ml|l|ltr|litre|liter)\b", re.I)
_SINGLE = re.compile(r"^\s*(\d+\.?\d*)\s*(kg|g|gm|gram|grams|ml|l|ltr|litre|liter)\s*$", re.I)
_NAMECOUNT = [re.compile(r"pack\s*of\s*(\d+)", re.I), re.compile(r"(\d+)\s*in\s*1", re.I),
              re.compile(r"(\d+)\s*-\s*pack", re.I), re.compile(r"combo\s*of\s*(\d+)", re.I),
              re.compile(r"(\d+)\s*[xX]\s*\d", re.I), re.compile(r"\*\s*(\d+)\b", re.I),      # "Pet*8"
              re.compile(r"\bset\s*of\s*(\d+)", re.I)]


def to_base(val, unit):
    """A stated size -> base g/ml (kg/l x1000)."""
    try:
        v = float(val)
    except (TypeError, ValueError):
        return None
    u = (unit or "").lower()
    return v * 1000 if u in ("kg", "l", "ltr", "litre", "liter") else v


def name_count(nm):
    for r in _NAMECOUNT:
        m = r.search(nm or "")
        if m:
            try:
                n = int(m.group(1))
                if n >= 2:
                    return n
            except (TypeError, ValueError):
                pass
    return None


def is_multi(rec):
    pk = int(float(rec.get("pack_count") or 1))
    return (pk > 1 or str(rec.get("is_multipack") or "").strip().lower() in ("true", "1", "yes")
            or RP.is_multipack_name(rec.get("product_name") or ""))


def _packtexts(rec, pt_by_id):
    return [pt_by_id.get(i, "") for i in re.findall(r"[a-z0-9]+\|\d+", rec.get("listing_ids") or "")]


def _guard_single(size, count, source, smax):
    """HIDDEN-multipack guard (C-hidden). On a UNIT-based shelf (config single_max_ml_g set), a product
    resolved as a SINGLE whose size EXCEEDS the biggest a real single reaches is a pack HIDING in the size
    — Maggi 840g with pack_count=1 and no 'Pack of N' is really a 12-pack, and was falsely scored as an
    840g single → false 'only you' on the market leader. We don't fake a count; we quarantine it to
    missing-data (blank beats wrong). Fires ONLY where the shelf declares single_max, so genuine large
    singles (a 5L oil bottle) are never touched — the size/price envelope can't tell these apart on its
    own (it's polluted by the very packs we're catching), so this is a per-shelf CATEGORY parameter."""
    if count == 1 and smax and size and size > smax:
        return None, 1, "unresolved-oversize", False
    return size, count, source, True


def resolve(rec, pt_by_id, lo, hi, vis=None, smax=0):
    """Consolidated per-unit resolution — every signal, in priority order. Returns (unit_size base g/ml,
    unit_count, source, resolved). vis = {'count', 'unit_size', 'unit'} from the pack-vision pass, or None.
      COUNT     : pack_text 'N x M' > name 'Pack of N' > AI image (catches wrong scrape flags) > pack_count
      UNIT_SIZE : pack_text 'N x M' > AI legible read > pack_text single > qty(if single) > qty-in-range >
                  qty/count-in-range > unresolved
    The AI's biggest job here is COUNT-correction: many pack_count=2/3 scrape tags are wrong (single-unit
    hero shot), so a vision count=1 turns a false-multipack back into a clean, scorable single."""
    try:
        qty = float(rec.get("qty_ml_or_g") or 0)
    except (TypeError, ValueError):
        qty = 0
    try:
        price = float(rec.get("min_price") or 0)
    except (TypeError, ValueError):
        price = 0
    if qty <= 0 or price <= 0:
        return None, None, "no-size-or-price", False
    texts = _packtexts(rec, pt_by_id)
    blob = " ".join(t for t in texts if t)
    # Tier 1 — platform states "N x M unit" outright (count AND size, ~100%).
    m = _NXM.search(blob)
    if m:
        u = to_base(m.group(2), m.group(3))
        if u and u > 0:
            return u, int(m.group(1)), "packtext-NxM", True
    # COUNT: name is authoritative (the SKU title); else the vision image (corrects scrape flags); else pack_count.
    ncnt = name_count(rec.get("product_name"))
    pk = int(float(rec.get("pack_count") or 1))
    if ncnt:
        count, csrc = ncnt, "name"
    elif vis and vis.get("count"):
        count, csrc = int(vis["count"]), "vision"
    elif pk > 1:
        count, csrc = pk, "packcount"
    else:
        count, csrc = 1, "single"
    # UNIT SIZE — best available.
    if vis and vis.get("unit_size"):
        u = to_base(vis.get("unit_size"), vis.get("unit"))
        if u and u > 0:
            return _guard_single(u, count, "vision-size", smax)
    sizes = [to_base(mm.group(1), mm.group(2)) for t in texts for mm in [_SINGLE.match(t.strip())] if mm]
    sizes = [s for s in sizes if s and s > 0]
    if sizes:
        return _guard_single(sizes[0], count, "packtext-single", smax)
    if count == 1:                                        # a would-be single
        return _guard_single(qty, 1, "single", smax)
    for u in (qty, qty / count):                          # reconcile: qty per-unit or pack-total
        if lo * 0.6 <= u <= hi * 1.6:
            return u, count, "reconcile", True
    if lo * 0.6 <= qty <= hi * 1.6:
        return qty, count, "reconcile-loose", True
    return None, count, "unresolved", False


def _band(vals):
    vals = [v for v in vals if v and v > 0]
    if len(vals) > 8:
        q = statistics.quantiles(vals, n=20)
        return q[0], q[-1], statistics.median(vals)          # 5th pct, 95th pct, median
    return (min(vals) if vals else 0), (max(vals) if vals else 1), (statistics.median(vals) if vals else 1)


def _single_envelope(rows):
    """The shelf's genuine-SINGLE size + price bands (from clean singles) — used to catch HIDDEN
    multipacks: a 'single' far larger or pricier than any real single is a pack in disguise."""
    sizes, prices = [], []
    for r in rows:
        if RP.data_reliable(r):
            try:
                sizes.append(float(r["qty_ml_or_g"]))
            except (TypeError, ValueError, KeyError):
                pass
            try:
                prices.append(float(r.get("min_price") or 0))
            except (TypeError, ValueError):
                pass
    slo, shi, smed = _band(sizes)
    _, phi, _ = _band(prices)
    return slo, shi, smed, phi


def _load_vision():
    """pack-vision verdicts {cly_riv_id: {count, unit_size, unit}} — the residual pack photos read by AI."""
    mf = os.path.join(work, "manifest.json")
    if not os.path.exists(mf):
        return {}
    man = {m["id"]: m["rid"] for m in json.load(open(mf))}
    V = {}
    for vf in glob.glob(os.path.join(work, "verdict_*.json")):
        try:
            for i, v in json.load(open(vf)).items():
                if i in man:
                    V[man[i]] = v
        except Exception:
            pass
    return V


def build():
    rows = list(csv.DictReader(open(os.path.join(outdir, "rival_products.csv"))))
    pt_by_id = {f"{r['platform']}|{r['source_id']}": (r.get("pack_text") or "") for r in json.load(open(RP.normalized(SUB)))}
    lo, hi, med, phi = _single_envelope(rows)
    smax = RP.single_max(SUB)                 # shelf's max genuine-single size (0 = off); above it a "single" is a hidden pack
    vision = _load_vision()
    units, residual, src = {}, [], {}
    for r in rows:
        rid = r["cly_riv_id"]
        usize, cnt, source, ok = resolve(r, pt_by_id, lo, hi, vis=vision.get(rid), smax=smax)
        src[source] = src.get(source, 0) + 1
        try:
            price = float(r.get("min_price") or 0)
        except (TypeError, ValueError):
            price = 0
        units[rid] = {"unit_size": round(usize, 2) if usize else None, "unit_count": cnt,
                      "unit_price": round(price / cnt, 2) if (ok and cnt) else None,
                      "is_multi": bool(ok and cnt and cnt > 1), "source": source, "resolved": ok}
        if not ok:
            residual.append({"cly_riv_id": rid, "name": r["product_name"], "image_url": r.get("image_url", ""),
                             "qty": r.get("qty_ml_or_g"), "pack_count": r.get("pack_count")})
    json.dump(units, open(os.path.join(outdir, "pack_units.json"), "w"), indent=1)
    json.dump(residual, open(os.path.join(outdir, "pack_residual.json"), "w"), indent=1)
    n = len(rows); ok = sum(1 for u in units.values() if u["resolved"])
    print(f"PACK RESOLVER · {SUB}: {ok}/{n} resolved ({round(100*ok/n)}%) · {len(residual)} unresolved · vision available on {len(vision)}")
    print("  by source: " + " · ".join(f"{k}:{v}" for k, v in sorted(src.items(), key=lambda kv: -kv[1])))
    return units, residual


# ---- Tier 3 AI vision on the residual (mirrors form_brain prep/ingest) ------------------------------
def thumb(u, w=400):
    if not u:
        return u
    if "media-assets.swiggy.com" in u and "/upload/" in u:
        return u.replace("/upload/", f"/upload/w_{w},h_{w},c_fit,q_auto,f_auto/", 1)
    if "cdn.zeptonow.com/production/" in u:
        return u.replace("/production/", f"/production/tr:w-{w},h-{w}/", 1)
    if "cdn.grofers.com/" in u:
        return u.replace("cdn.grofers.com/", f"cdn.grofers.com/cdn-cgi/image/width={w},quality=80/", 1)
    return u


def prep():
    os.makedirs(os.path.join(work, "img"), exist_ok=True)
    residual = json.load(open(os.path.join(outdir, "pack_residual.json")))

    def dl(i_r):
        i, r = i_r
        p = os.path.join(work, "img", f"{i:03d}.jpg")
        try:
            req = urllib.request.Request(thumb(r["image_url"]), headers={"User-Agent": "Mozilla/5.0"})
            open(p, "wb").write(urllib.request.urlopen(req, timeout=25).read())
            return {"id": f"{i:03d}", "file": p, "rid": r["cly_riv_id"], "name": r["name"][:70],
                    "qty": r.get("qty"), "pack_count": r.get("pack_count")}
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=12) as ex:
        man = [m for m in ex.map(dl, list(enumerate(residual))) if m]
    json.dump(man, open(os.path.join(work, "manifest.json"), "w"), indent=1)
    for f in glob.glob(os.path.join(work, "batch*.txt")) + glob.glob(os.path.join(work, "verdict_*.json")):
        os.remove(f)
    B = 28
    for bi in range(0, len(man), B):
        lines = [f"{m['id']} | {m['file']} | listed_qty={m['qty']} pack_count={m['pack_count']} | {m['name']}" for m in man[bi:bi + B]]
        open(os.path.join(work, f"batch{bi // B}.txt"), "w").write("\n".join(lines))
    print(f"PACK VISION PREP · {SUB}: {len(man)}/{len(residual)} imgs · {(len(man)+B-1)//B} batches -> {work}")


def ingest():
    man = {m["id"]: m for m in json.load(open(os.path.join(work, "manifest.json")))}
    V = {}
    for vf in glob.glob(os.path.join(work, "verdict_*.json")):
        V.update(json.load(open(vf)))
    if not V:
        sys.exit(f"no verdicts — save agent JSON to {work}/verdict_<n>.json first")
    prod = {r["cly_riv_id"]: r for r in csv.DictReader(open(os.path.join(outdir, "rival_products.csv")))}
    cache_path = os.path.join(outdir, "pack_units.json")
    units = json.load(open(cache_path))
    added = 0
    for mid, m in man.items():
        v = V.get(mid)
        if not v:
            continue
        try:
            cnt = int(v.get("count") or 0)
            usize = to_base(v.get("unit_size"), v.get("unit"))
        except (TypeError, ValueError):
            continue
        if cnt >= 1 and usize and usize > 0:
            r = prod.get(m["rid"], {})
            try:
                price = float(r.get("min_price") or 0)
            except (TypeError, ValueError):
                price = 0
            units[m["rid"]] = {"unit_size": round(usize, 2), "unit_count": cnt,
                               "unit_price": round(price / cnt, 2) if cnt else None,
                               "is_multi": cnt > 1, "source": "vision", "resolved": True}
            added += 1
    json.dump(units, open(cache_path, "w"), indent=1)
    print(f"PACK VISION INGEST · {SUB}: +{added} resolved by vision -> pack_units.json")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    {"build": build, "prep": prep, "ingest": ingest}.get(mode, build)()

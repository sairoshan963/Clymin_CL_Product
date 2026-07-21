#!/usr/bin/env python3
"""
Garuda · SUPER VERIFY page — one browsable card per product, with a super-filter panel so any
reviewer can walk every product and ask "why is this matched?".

Card shows the EVIDENCE (per-app display name / size / pack / price / MRP / image-sim) + a SOURCE
badge (rules · rules+image · cascade · single · held) so the reason is eyeball-able.

Filters: category · subcategory · app-count (3/2/1) · match-type (rules / rules+image / cascade /
single / held) · pack-format (single / multipack) · price range · MRP range · text search.

Covers ALL subcats in CONFIG (7 original categories + noodles). Writes garuda-intel/PRODUCT_VERIFY_SUPER.html
Run: python3 garuda/src/make_super_verify.py
"""
import json, os
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")


def load(p):
    return json.load(open(p)) if os.path.exists(p) else []


def img_url(platform, ref):
    if not ref:
        return None
    ref = str(ref)
    if ref.startswith("http"):
        return ref
    if platform == "instamart":
        return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":
        return "https://cdn.zeptonow.com/production/" + ref
    return None


def thumb_url(u, w=200):
    """Rewrite a full CDN image URL to request a ~w px thumbnail (all 3 CDNs support on-the-fly resize).
    Full images are 250-575 KB; these thumbs are 3-10 KB → ~50-100x faster page load, no local storage."""
    if not u:
        return None
    if "media-assets.swiggy.com" in u and "/upload/" in u:      # Swiggy = Cloudinary
        return u.replace("/upload/", f"/upload/w_{w},h_{w},c_fit,q_auto,f_auto/", 1)
    if "cdn.zeptonow.com/production/" in u:                       # Zepto = ImageKit-style
        return u.replace("/production/", f"/production/tr:w-{w},h-{w}/", 1)
    if "cdn.grofers.com/" in u:                                   # Blinkit/grofers = Cloudflare
        return u.replace("cdn.grofers.com/", f"cdn.grofers.com/cdn-cgi/image/width={w},quality=75/", 1)
    return u


def pair_set(records):
    """frozenset-keyed set of confirmed (platform,source_id) pairs."""
    out = set()
    for c in records:
        out.add(frozenset({(c["a"]["platform"], str(c["a"]["source_id"])),
                            (c["b"]["platform"], str(c["b"]["source_id"]))}))
    return out


products = []
raw_cat = {}   # {category: {platform: raw listing count}}
raw_sub = {}   # {subcat:   {platform: raw listing count}}
for sub, cfg in SC.CONFIG.items():
    cat = cfg.get("category")
    if not cat:
        continue
    d = SC.out_dir(sub)
    masters = load(os.path.join(d, "mapped.json"))
    if not masters:
        continue
    # clean records → full evidence per (platform, source_id)
    idx = {}
    raw_cat.setdefault(cat, {p: 0 for p in APPS})
    raw_sub.setdefault(sub, {p: 0 for p in APPS})
    for p in APPS:
        recs = load(os.path.join(d, f"{p}_clean.json"))
        raw_cat[cat][p] += len(recs)
        raw_sub[sub][p] += len(recs)
        for r in recs:
            idx[(p, str(r["source_id"]))] = r
    img_pairs = pair_set(load(os.path.join(d, "_image_confirmed.json")))
    casc_pairs = pair_set(load(os.path.join(d, "_cascade_matched.json")))

    # counterpart map: for a HELD listing, the plausible (unverified) counterpart(s) on other apps,
    # so held cards can SHOW the doubt as a group ("same or different?") instead of a lone single.
    def _side_of(platform, sid, fallback=""):
        r = idx.get((platform, str(sid)), {})
        return {"app": platform, "name": r.get("name") or fallback,
                "size": r.get("pack_text") or r.get("net_weight_g"),
                "price": r.get("price"), "mrp": r.get("mrp"),
                "img": thumb_url(img_url(platform, r.get("image_url")))}
    cp_map = {}
    for src in ("_review_pairs.json", "_review_queue.json"):
        recs = load(os.path.join(d, src))
        for c in recs:
            if "a" in c and isinstance(c["a"], dict):
                a, b = c["a"], c["b"]
            else:
                ref = c.get("ref")
                if not isinstance(ref, dict):
                    continue   # TEXT review_queue entries carry a master_id string, not a/b — skip
                a, b = ref.get("a"), ref.get("b")
            if not (isinstance(a, dict) and isinstance(b, dict)):
                continue
            ka = (a["platform"], str(a["source_id"])); kb = (b["platform"], str(b["source_id"]))
            cp_map.setdefault(ka, []).append(_side_of(*kb, b.get("name", "")))
            cp_map.setdefault(kb, []).append(_side_of(*ka, a.get("name", "")))

    # indexes to explain WHY a product is single (coverage vs same-brand-elsewhere-different-pack/size)
    by_b, by_bs = {}, {}
    for m in masters:
        b = (m.get("brand") or "").strip().lower()
        if not b:
            continue
        plats = set(m.get("matches", {}).keys())
        by_b.setdefault(b, set()).update(plats)
        by_bs.setdefault((b, m.get("qty_ml_or_g")), set()).update(plats)

    for m in masters:
        # member (platform, source_id) set = primaries + extras
        members = set()
        sides = []
        for p, e in m.get("matches", {}).items():
            members.add((p, str(e["source_id"])))
            r = idx.get((p, str(e["source_id"])), {})
            sides.append({"app": p, "sid": str(e["source_id"]),   # sid = dedup key (stage-3.5)
                          "name": r.get("name") or e.get("name") or "",
                          "size": r.get("pack_text") or r.get("net_weight_g") or m.get("qty_ml_or_g"),
                          "price": e.get("price") or r.get("price"), "mrp": e.get("mrp") or r.get("mrp"),
                          "img": thumb_url(img_url(p, r.get("image_url")))})
        for ex in m.get("extras", []):
            members.add((ex["platform"], str(ex["source_id"])))

        n = m.get("n_platforms", 0)
        status = m.get("review_status", "")
        flag = m.get("flag_reason")
        # type + source badge
        if n >= 2:
            used_casc = any(pr <= members for pr in casc_pairs)
            used_img = any(pr <= members for pr in img_pairs)
            source = "cascade" if used_casc else ("rules+image" if used_img else "rules")
            ptype = "held" if (flag and "prices disagree" in flag) else "matched"
        else:
            ptype = "single" if status == "single" else "held"
            source = "single" if ptype == "single" else "held"

        # WHY single: coverage (brand not elsewhere) · pack (same brand+size elsewhere) · size (brand elsewhere, diff size)
        sreason = ""
        if ptype == "single":
            b = (m.get("brand") or "").strip().lower()
            myp = set(m.get("matches", {}).keys())
            if b and (by_bs.get((b, m.get("qty_ml_or_g")), set()) - myp):
                sreason = "pack-elsewhere"
            elif b and (by_b.get(b, set()) - myp):
                sreason = "size-elsewhere"
            else:
                sreason = "coverage"

        # for HELD products: attach the plausible unverified counterpart(s) so the card shows the doubt
        counterparts = []
        if ptype == "held":
            seen_cp = set()
            for mk in members:
                for cp in cp_map.get(mk, []):
                    ck = (cp["app"], cp["name"])
                    if ck not in seen_cp:
                        seen_cp.add(ck); counterparts.append(cp)

        nl = len(m.get("matches", {})) + len(m.get("extras", []))   # raw listings inside this product
        prices = [s["price"] for s in sides if isinstance(s.get("price"), (int, float))]
        mrps = [s["mrp"] for s in sides if isinstance(s.get("mrp"), (int, float))]
        products.append({
            "cat": cat, "sub": sub, "type": ptype, "source": source, "n": n, "nl": nl,
            "name": m.get("display_name") or (sides[0]["name"] if sides else ""),
            "brand": m.get("brand") or "", "variant": m.get("variant") or "",
            "pack": "multipack" if (m.get("pack_count") or 1) > 1 else "single",
            "pack_count": m.get("pack_count") or 1, "sreason": sreason,
            "conf": m.get("confidence"), "flag": flag,
            "price": min(prices) if prices else None, "mrp": min(mrps) if mrps else None,
            "sides": sides, "cp": counterparts,
        })

# --- GLOBAL DEDUP (stage-3.5): the SAME product can be built on TWO subcategory shelves
# (Schweppes in soft-drinks AND soda-mixers; Maaza in fruit-juices AND mango-drinks), because we
# process per-subcategory. Two records that SHARE ANY listing are the SAME product → merge them into
# one card carrying every shelf it appears on. Without this, counts are inflated and a rival could
# be listed twice. (measured: 8,901 records -> 7,891 real products; 802 matched -> 769.)
_par = {}
def _find(x):
    _par.setdefault(x, x)
    while _par[x] != x:
        _par[x] = _par[_par[x]]; x = _par[x]
    return x
def _union(a, b):
    ra, rb = _find(a), _find(b)
    if ra != rb:
        _par[ra] = rb

_by_listing = {}
for i, p in enumerate(products):
    _find(i)
    for s in p["sides"]:
        key = (s["app"], s.get("sid"))
        if key[1] is None:
            continue
        if key in _by_listing:
            _union(_by_listing[key], i)
        else:
            _by_listing[key] = i

_groups = {}
for i, p in enumerate(products):
    _groups.setdefault(_find(i), []).append(p)

_merged = []
for grp in _groups.values():
    base = max(grp, key=lambda p: (p.get("n") or 0, len(p["sides"])))   # richest record wins
    shelves = sorted({f'{p["cat"]}/{p["sub"]}' for p in grp})
    seen_side, sides = set(), []
    for p in grp:
        for s in p["sides"]:
            k = (s["app"], s.get("sid"))
            if k not in seen_side:
                seen_side.add(k); sides.append(s)
    base = dict(base)
    base["sides"] = sides
    base["shelves"] = shelves          # every subcategory shelf this product appears on
    base["nshelf"] = len(shelves)
    _merged.append(base)
_dupes = len(products) - len(_merged)
products = _merged
print(f"  global dedup: merged {_dupes} duplicate product records (same product on 2+ shelves)")

# order for review: matched first (the review priority), then held, then single; interleaved by category
_ord = {"matched": 0, "held": 1, "single": 2}
products.sort(key=lambda p: (_ord.get(p["type"], 3), p["cat"], p["sub"], -(p.get("n") or 0)))

print(f"assembled {len(products)} products across {len({p['cat'] for p in products})} categories")
from collections import Counter
print("  by type:", dict(Counter(p["type"] for p in products)))
print("  by source:", dict(Counter(p["source"] for p in products)))

RAW = {"cat": raw_cat, "sub": raw_sub,
       "all": {p: sum(v[p] for v in raw_cat.values()) for p in APPS}}
DATA = json.dumps(products, ensure_ascii=False, separators=(",", ":"))
RAWJSON = json.dumps(RAW, ensure_ascii=False, separators=(",", ":"))
OUT = os.path.join(SC.ROOT, "garuda-intel", "PRODUCT_VERIFY_SUPER.html")

HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Garuda · Super Verify</title>
<style>
:root{--bg:#0f1115;--panel:#171a21;--card:#1c2029;--line:#2a2f3a;--ink:#e6e9ef;--mut:#8b93a3;--acc:#5b9dff;
--rules:#3fb950;--img:#d29922;--casc:#a371f7;--single:#58a6ff;--held:#f85149;}
@media(prefers-color-scheme:light){:root{--bg:#f6f7f9;--panel:#fff;--card:#fff;--line:#e3e6ea;--ink:#1b1f27;--mut:#5b6472;--acc:#2563eb;}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:14px 18px;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg);z-index:5;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
h1{margin:0;font-size:17px}.sub{color:var(--mut);font-size:12px;margin-top:2px}
.hdrright{text-align:right;font-size:12px;color:var(--mut);white-space:nowrap}
.hdrright b{font-size:18px;color:var(--ink);font-variant-numeric:tabular-nums}
.hdrright .big{color:var(--rules)}
.wrap{display:grid;grid-template-columns:270px 1fr;gap:0;align-items:start}
.filters{padding:14px;border-right:1px solid var(--line);position:sticky;top:56px;max-height:calc(100vh - 56px);overflow:auto}
.fg{margin-bottom:14px}.fg label{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.5px;color:var(--mut);margin-bottom:5px}
select,input{width:100%;padding:6px 8px;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:6px;font-size:13px}
.chips{display:flex;flex-wrap:wrap;gap:5px}.chip{padding:4px 9px;border:1px solid var(--line);border-radius:14px;font-size:12px;cursor:pointer;background:var(--panel);user-select:none}
.chip.on{background:var(--acc);color:#fff;border-color:var(--acc)}
.row2{display:flex;gap:6px}.row2 input{width:50%}
.results{padding:14px}
.count{color:var(--mut);font-size:13px;margin-bottom:10px}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;padding:10px 12px;background:var(--panel);border:1px solid var(--line);border-radius:8px}
.stat{font-size:12.5px;white-space:nowrap}.stat b{font-size:15px;font-variant-numeric:tabular-nums}
.stat .dot{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:4px;vertical-align:middle}
.dot.rules{background:var(--rules)}.dot.ri{background:var(--img)}.dot.casc{background:var(--casc)}.dot.single{background:var(--single)}.dot.held{background:var(--held)}
.stat.sep{border-left:1px solid var(--line);padding-left:10px;margin-left:2px}
#cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;display:flex;flex-direction:column;gap:9px}
.imgs{display:flex;gap:6px;justify-content:center;flex-wrap:wrap}
.ph{display:flex;flex-direction:column;align-items:center;gap:3px}
.ph img{width:100px;height:100px;object-fit:contain;background:#fff;border:1px solid var(--line);border-radius:8px}
.ph .none{width:100px;height:100px;display:flex;align-items:center;justify-content:center;background:var(--panel);border:1px dashed var(--line);border-radius:8px;color:var(--mut);font-size:10px}
.ph .apl{font-size:10px;color:var(--mut);text-transform:capitalize}
.ctop{display:flex;align-items:flex-start;gap:6px;flex-wrap:wrap}
.nm{font-weight:600;font-size:13.5px;width:100%;line-height:1.3}
.b{font-size:10.5px;padding:2px 7px;border-radius:10px;font-weight:600;white-space:nowrap}
.b.rules{background:var(--rules);color:#03210b}.b.ri{background:var(--img);color:#241a02}.b.casc{background:var(--casc);color:#1a0733}
.b.single{background:var(--single);color:#04203f}.b.held{background:var(--held);color:#2b0605}
.b.app{background:var(--panel);color:var(--mut);border:1px solid var(--line)}
.pl{display:flex;justify-content:space-between;gap:8px;font-size:12px;border-top:1px solid var(--line);padding-top:5px}
.pl .ap{color:var(--mut);text-transform:capitalize;min-width:64px}.pl .nmm{flex:1;font-size:11px}
.pl .pr{white-space:nowrap;font-variant-numeric:tabular-nums;text-align:right}
.meta{color:var(--mut);font-size:11.5px;margin-top:7px}
.flag{color:var(--held);font-size:11.5px;margin-top:5px}
.cpwrap{border:1px dashed var(--held);border-radius:8px;padding:8px;margin-top:4px}
.cphd{font-size:11px;color:var(--held);font-weight:600;margin-bottom:6px}
.cpimgs{display:flex;gap:6px;flex-wrap:wrap;justify-content:center}
.cpimgs .ph img,.cpimgs .ph .none{width:80px;height:80px}
</style></head><body>
<header><div><h1>Garuda · Super Verify</h1><div class="sub"><b>__L__</b> listings scraped → <b>__N__</b> distinct products · walk every product, read the evidence, ask "why matched?"</div></div>
<div class="hdrright" id="hdrright"></div></header>
<div class="wrap">
<div class="filters">
 <div class="fg"><label>Search (brand / name)</label><input id="q" placeholder="e.g. maggi, silk, amul"></div>
 <div class="fg"><label>Category</label><select id="cat"></select></div>
 <div class="fg"><label>Subcategory</label><select id="sub"></select></div>
 <div class="fg"><label>App coverage</label><div class="chips" id="napp">
   <span class="chip" data-n="3">3 apps</span><span class="chip" data-n="2">2 apps</span><span class="chip" data-n="1">single app</span></div></div>
 <div class="fg"><label>Platform (present on)</label><div class="chips" id="plat">
   <span class="chip" data-pl="blinkit">Blinkit</span><span class="chip" data-pl="instamart">Instamart</span><span class="chip" data-pl="zepto">Zepto</span></div></div>
 <div class="fg"><label>Match type</label><div class="chips" id="src">
   <span class="chip" data-s="rules">rules</span><span class="chip" data-s="rules+image">rules+image</span>
   <span class="chip" data-s="cascade">cascade</span><span class="chip" data-s="single">single</span><span class="chip" data-s="held">held/unsure</span></div></div>
 <div class="fg"><label>Pack format</label><div class="chips" id="pack">
   <span class="chip" data-p="single">single-pack</span><span class="chip" data-p="multipack">multipack</span></div></div>
 <div class="fg"><label>Price (min ₹)</label><div class="row2"><input id="pmin" type="number" placeholder="min"><input id="pmax" type="number" placeholder="max"></div></div>
 <div class="fg"><label>MRP (min ₹)</label><div class="row2"><input id="mmin" type="number" placeholder="min"><input id="mmax" type="number" placeholder="max"></div></div>
</div>
<div class="results"><div class="stats" id="stats"></div><div class="stats" id="platstats"></div><div class="count" id="count"></div><div id="cards"></div></div>
</div>
<script>
const DATA=__DATA__;
const RAW=__RAW__;
const SB={rules:'rules',"rules+image":'ri',cascade:'casc',single:'single',held:'held'};
const napp=new Set(),src=new Set(),pack=new Set(),plat=new Set();
function fillCats(){const c=document.getElementById('cat');const cats=[...new Set(DATA.map(d=>d.cat))].sort();
 c.innerHTML='<option value="">All categories</option>'+cats.map(x=>`<option>${x}</option>`).join('');fillSubs();}
function fillSubs(){const cat=document.getElementById('cat').value;const s=document.getElementById('sub');
 const subs=[...new Set(DATA.filter(d=>!cat||d.cat===cat).map(d=>d.sub))].sort();
 s.innerHTML='<option value="">All subcategories</option>'+subs.map(x=>`<option>${x}</option>`).join('');}
function chipWire(id,set,attr){document.querySelectorAll('#'+id+' .chip').forEach(ch=>ch.onclick=()=>{
 const v=ch.dataset[attr];ch.classList.toggle('on');ch.classList.contains('on')?set.add(v):set.delete(v);render();});}
function num(id){const v=parseFloat(document.getElementById(id).value);return isNaN(v)?null:v;}
function render(){
 const cat=document.getElementById('cat').value,sub=document.getElementById('sub').value;
 const q=document.getElementById('q').value.toLowerCase().trim();
 const pmin=num('pmin'),pmax=num('pmax'),mmin=num('mmin'),mmax=num('mmax');
 let out=DATA.filter(d=>{
  if(cat&&d.cat!==cat)return 0; if(sub&&d.sub!==sub)return 0;
  if(napp.size&&!napp.has(String(d.n)))return 0;
  if(plat.size){const aps=new Set(d.sides.map(s=>s.app));for(const p of plat)if(!aps.has(p))return 0;}
  if(src.size&&!src.has(d.source))return 0;
  if(pack.size&&!pack.has(d.pack))return 0;
  if(pmin!=null&&(d.price==null||d.price<pmin))return 0; if(pmax!=null&&(d.price==null||d.price>pmax))return 0;
  if(mmin!=null&&(d.mrp==null||d.mrp<mmin))return 0; if(mmax!=null&&(d.mrp==null||d.mrp>mmax))return 0;
  if(q){const hay=(d.name+' '+d.brand+' '+d.sides.map(s=>s.name).join(' ')).toLowerCase();if(!hay.includes(q))return 0;}
  return 1;});
 // exact counts for the current filtered set (for the Yash review)
 const c={n:out.length,nl:0,matched:0,single:0,held:0,rules:0,ri:0,casc:0,cov:0,packe:0,sizee:0};
 out.forEach(d=>{
  c.nl+=(d.nl||1);
  if(d.type==='matched'){c.matched++;
    if(d.source==='rules')c.rules++;else if(d.source==='rules+image')c.ri++;else if(d.source==='cascade')c.casc++;}
  else if(d.type==='single'){c.single++;
    if(d.sreason==='coverage')c.cov++;else if(d.sreason==='pack-elsewhere')c.packe++;else if(d.sreason==='size-elsewhere')c.sizee++;}
  else c.held++;});
 document.getElementById('stats').innerHTML=
  `<div class="stat"><b>${c.nl.toLocaleString()}</b> listings → <b>${c.n.toLocaleString()}</b> products</div>`+
  `<div class="stat sep"><b>${c.matched}</b> matched</div>`+
  `<div class="stat"><span class="dot rules"></span>${c.rules} rules</div>`+
  `<div class="stat"><span class="dot ri"></span>${c.ri} +image</div>`+
  `<div class="stat"><span class="dot casc"></span>${c.casc} cascade</div>`+
  `<div class="stat sep"><span class="dot single"></span><b>${c.single}</b> single</div>`+
  `<div class="stat" title="brand not on other apps">${c.cov} coverage</div>`+
  `<div class="stat" title="same brand+size elsewhere, different pack">${c.packe} pack-elsewhere</div>`+
  `<div class="stat" title="same brand elsewhere, different size">${c.sizee} size-elsewhere</div>`+
  `<div class="stat sep"><span class="dot held"></span><b>${c.held}</b> held/unsure</div>`;
 // per-platform: raw scraped listings (by current scope) + how many landed in a matched product (filtered set)
 const rawscope = sub?(RAW.sub[sub]||{}) : (cat?(RAW.cat[cat]||{}):RAW.all);
 const pm={blinkit:0,instamart:0,zepto:0};
 out.forEach(d=>{if(d.type==='matched')d.sides.forEach(s=>{if(pm[s.app]!=null)pm[s.app]++;});});
 const rawtot=(rawscope.blinkit||0)+(rawscope.instamart||0)+(rawscope.zepto||0);
 document.getElementById('platstats').innerHTML=
  `<div class="stat"><b>${rawtot.toLocaleString()}</b> listings scraped</div>`+
  ['blinkit','instamart','zepto'].map(p=>
   `<div class="stat sep">${p}: <b>${(rawscope[p]??0).toLocaleString()}</b> <span style="color:var(--mut)">scraped · ${pm[p]} in a match</span></div>`).join('');
 const CAP=900;const shown=out.slice(0,CAP);
 document.getElementById('count').textContent=`showing ${Math.min(CAP,out.length)} of ${out.length} cards`+(out.length>CAP?' — matched & held shown first; filter a category/type to see singles':'');
 document.getElementById('cards').innerHTML=shown.map(card).join('');}
function card(d){
 const sb=SB[d.source]||'held';
 const badges=`<span class="b ${sb}">${d.source}</span>`+
  (d.type==='matched'?`<span class="b app">${d.n}-app</span>`:(d.type==='single'?`<span class="b app">1-app</span>`:''))+
  `<span class="b app">${d.pack==='single'?'single-pack':'multipack ×'+d.pack_count}</span>`+
  (d.type==='single'&&d.sreason?`<span class="b app">why: ${d.sreason}</span>`:'')+
  (d.nshelf>1?`<span class="b ri" title="${(d.shelves||[]).join(' + ')}">on ${d.nshelf} shelves</span>`:'')+
  (d.conf!=null?`<span class="b app">conf ${d.conf}</span>`:'');
 const imgs=d.sides.map(s=>`<div class="ph">${s.img?`<img loading="lazy" src="${s.img}" alt="">`:'<div class="none">no img</div>'}<span class="apl">${s.app}</span></div>`).join('');
 const lines=d.sides.map(s=>`<div class="pl"><span class="ap">${s.app}</span><span class="nmm">${esc(s.name)}<div class="meta">${s.size??''}</div></span><span class="pr">₹${s.price??'-'}<div class="meta">MRP ${s.mrp??'-'}</div></span></div>`).join('');
 // HELD: show the plausible counterpart(s) as a group so you can judge same-or-different
 let cpblock='';
 if(d.cp&&d.cp.length){
   const cpi=d.cp.map(s=>`<div class="ph">${s.img?`<img loading="lazy" src="${s.img}" alt="">`:'<div class="none">no img</div>'}<span class="apl">${s.app}</span></div>`).join('');
   const cpl=d.cp.map(s=>`<div class="pl"><span class="ap">${s.app}</span><span class="nmm">${esc(s.name)}<div class="meta">${s.size??''}</div></span><span class="pr">₹${s.price??'-'}</span></div>`).join('');
   cpblock=`<div class="cpwrap"><div class="cphd">⚠ possible counterpart on another app — SAME or DIFFERENT?</div><div class="cpimgs">${cpi}</div>${cpl}</div>`;
 }
 return `<div class="card">
  <div class="imgs">${imgs}</div>
  <div class="ctop"><span class="nm">${esc(d.name)}</span>${badges}</div>
  ${lines}
  ${cpblock}
  <div class="meta">${d.cat} · ${d.sub}${d.variant&&d.variant!=='regular'?' · '+esc(d.variant):''}</div>
  ${d.flag?`<div class="flag">⚠ ${esc(d.flag)}</div>`:''}</div>`;}
function esc(s){return String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
document.getElementById('cat').onchange=()=>{fillSubs();render();};
document.getElementById('sub').onchange=render;
['q','pmin','pmax','mmin','mmax'].forEach(id=>document.getElementById(id).oninput=render);
chipWire('napp',napp,'n');chipWire('src',src,'s');chipWire('pack',pack,'p');chipWire('plat',plat,'pl');
// fixed global summary (top-right) — the headline for the review
(function(){const m=DATA.filter(d=>d.type==='matched');const ml=m.reduce((a,d)=>a+(d.nl||0),0);
 document.getElementById('hdrright').innerHTML=
  `<b class="big">${m.length}</b> matched products<br>from <b>${ml.toLocaleString()}</b> listings`;})();
fillCats();render();
</script></body></html>"""

total_listings = sum(RAW["all"].values())
html = (HTML.replace("__DATA__", DATA).replace("__RAW__", RAWJSON)
        .replace("__N__", f"{len(products):,}").replace("__L__", f"{total_listings:,}"))
open(OUT, "w").write(html)
print(f"→ {os.path.relpath(OUT, SC.ROOT)}  ({len(html)//1024} KB)")

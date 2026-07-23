#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 5 (part B) — REVIEW PAGE

Walk the rival output by eye: each product card shows its photo/attributes and its rival cards beside
it, so "why is this a rival?" is answerable at a glance. Reads the staged output (rivals.json from
Stage 4) — the grouped, deduped products with platform tags + per-app prices.

Run:  GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage5_review.py
Out:  garuda-rival-intel/<cat>/<sub>/RIVAL_REVIEW.html
"""
import json, os, sys, html

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
rj = json.load(open(os.path.join(outdir, "rivals.json")))

# photo per product (from Stage 3 grouped products, by cly_riv_id)
pj = json.load(open(os.path.join(outdir, "rival_products.json")))
PHOTO = {p["cly_riv_id"]: p.get("image_url", "") for p in pj}
N_LISTINGS = sum(int(p.get("n_listings", 1)) for p in pj)
N_PRODUCTS = len(pj)
N_DUP = N_LISTINGS - N_PRODUCTS
MRP = {p["cly_riv_id"]: p.get("mrp", "") for p in pj}
NLIST = {p["cly_riv_id"]: p.get("n_listings", 1) for p in pj}


def thumb(u, w=200):
    if not u:
        return ""
    if "media-assets.swiggy.com" in u and "/upload/" in u:
        return u.replace("/upload/", f"/upload/w_{w},h_{w},c_fit,q_auto,f_auto/", 1)
    if "cdn.zeptonow.com/production/" in u:
        return u.replace("/production/", f"/production/tr:w-{w},h-{w}/", 1)
    if "cdn.grofers.com/" in u:
        return u.replace("cdn.grofers.com/", f"cdn.grofers.com/cdn-cgi/image/width={w},quality=75/", 1)
    return u


rows = []
for p in rj["products"]:
    rows.append({
        "n": p["product_name"], "b": p["norm_brand"], "co": p["company"],
        "ty": p["type"], "fl": p["flavour"], "fm": p["form"], "sg": p["sugar"],
        "sz": p.get("unit_size") or p["qty_ml_or_g"], "szl": RP.size_label(p.get("unit_size") or p["qty_ml_or_g"], p.get("qty_unit")), "pk": p.get("unit_count") or 1, "ap": p["platforms"], "pr": p["price_by_app"],
        "img": thumb(PHOTO.get(p["cly_riv_id"], "")), "nr": p["n_rivals"],
        "bk": p.get("bucket", "matched"),
        "id": p["cly_riv_id"], "mrp": MRP.get(p["cly_riv_id"], ""), "nl": NLIST.get(p["cly_riv_id"], 1),
        "rv": [{"n": v["rival_name"], "b": v["rival_brand"], "sc": v["same_company"],
                "ty": v.get("rival_type",""), "fl": v.get("rival_flavour",""), "sg": v.get("rival_sugar",""),
                "fm": v["rival_form"], "sz": v.get("rival_unit_size") or v["rival_size_ml_g"], "szl": RP.size_label(v.get("rival_unit_size") or v["rival_size_ml_g"], v.get("rival_qty_unit")), "pk": v.get("rival_unit_count") or 1, "ap": v["rival_platforms"],
                "pr": v["rival_price_by_app"], "mrp": v.get("rival_mrp",""), "img": thumb(PHOTO.get(v["rival_id"], ""))}
               for v in p["rivals"]],
        "nct": p.get("n_cross_tier", 0),
        "ct": [{"n": v["rival_name"], "b": v["rival_brand"], "fm": v["rival_form"], "sz": v.get("rival_unit_size") or v["rival_size_ml_g"], "szl": RP.size_label(v.get("rival_unit_size") or v["rival_size_ml_g"], v.get("rival_qty_unit")),
                "pk": v.get("rival_unit_count") or 1, "ap": v["rival_platforms"], "pr": v["rival_price_by_app"],
                "ratio": v.get("price_ratio",""), "tier": v.get("tier",""), "img": thumb(PHOTO.get(v["rival_id"], ""))}
               for v in p.get("cross_tier", [])],
    })

MAXR = max((r["nr"] for r in rows), default=0)
DATA = json.dumps(rows, ensure_ascii=False)
from collections import Counter
_tc = Counter(r["ty"] for r in rows if r["ty"])
_fc = Counter(r["fl"] for r in rows if r["fl"])
_bc = Counter(r["b"] for r in rows if r["b"])
_fmc = Counter(r["fm"] for r in rows if r["fm"])
_pkc = Counter(("single" if str(r["pk"])=="1" else f"{r['pk']}-pack") for r in rows if r["pk"])
TYPES = sorted(_tc); FLAVS = sorted(_fc); BRANDS = sorted(_bc); FORMS = sorted(_fmc)
PACKS = ["single"] + sorted((k for k in _pkc if k!="single"), key=lambda x:int(x.split("-")[0]))


def opts(vals, counts):
    return "".join(f'<option value="{html.escape(v)}">{html.escape(v)} ({counts[v]})</option>' for v in vals)

TEMPLATE = r"""<!doctype html><meta charset="utf-8"><title>Rival review · @@SUB@@</title>
<style>
:root{--bg:#f5f6f8;--card:#ffffff;--line:#e4e7ec;--ink:#1a1d23;--dim:#697586;--warn:#b45309;--ok:#15803d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;z-index:9;background:#ffffffee;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:13px 18px}
h1{margin:0 0 3px;font-size:19px;font-weight:750}.sub{color:var(--dim);font-size:12px;margin-bottom:6px}.sub b{color:var(--ink);font-variant-numeric:tabular-nums}
.bands{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 10px}
.bandpill{font-size:12.5px;font-weight:750;border-radius:8px;padding:4px 11px;font-variant-numeric:tabular-nums}
.bandpill.sz{background:#eef4ff;border:1px solid #bcd4ff;color:#1d4ed8}.bandpill.pr{background:#fff4ec;border:1px solid #f3c99b;color:#b45309}
.bandsrc{font-size:11.5px;color:var(--dim);font-weight:700}.bandnote{font-size:11px;color:var(--dim)}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
select,input{background:#fff;color:var(--ink);border:1px solid var(--line);border-radius:7px;padding:7px 10px;font-size:13px}
input[type=search]{min-width:220px}
input[type=range]{width:120px;accent-color:#4c8dff;vertical-align:middle}
.rng{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:var(--dim)}.rng b{color:var(--ink);min-width:12px;text-align:center}
.stats{margin-top:10px;font-size:13.5px;color:var(--dim)}.stats b{color:var(--ink);font-variant-numeric:tabular-nums}
main{padding:16px 18px;display:grid;grid-template-columns:repeat(auto-fill,minmax(460px,1fr));gap:16px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:0 1px 2px #0000000d,0 3px 8px #0000000a}
.head{display:flex;gap:16px;padding:16px;border-bottom:1px solid var(--line);background:#fafbfc}
.ph{width:132px;height:132px;flex:none;background:#fff;border-radius:12px;display:flex;align-items:center;justify-content:center;padding:8px;overflow:hidden}
.ph img{max-width:100%;max-height:100%;object-fit:contain}.noimg{color:#aab2bd;font-size:10px}
.nm{font-weight:750;font-size:17px;line-height:1.3}.meta{color:var(--dim);font-size:13.5px;font-weight:600;margin-top:4px}
.tags{margin-top:6px}.tag{display:inline-block;background:#eef1f4;border:1px solid var(--line);border-radius:6px;padding:3px 9px;margin:4px 5px 0 0;font-size:12.5px;font-weight:600;color:var(--dim)}
.price{font-size:15.5px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:6px;color:var(--ink)}
.mrp{color:var(--dim);text-decoration:line-through;font-weight:600;font-size:12.5px;margin-left:6px}
.body{padding:12px 14px}.lbl{font-size:12.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--dim);margin-bottom:9px}
.rv{display:flex;gap:13px;align-items:flex-start;background:#f7f8fa;border:1px solid var(--line);border-radius:10px;padding:9px 11px;margin-bottom:8px}
.rv .ph{width:96px;height:96px;border-radius:11px}
.rvn{font-weight:700;font-size:14.5px}.rvm{color:var(--dim);font-size:12.5px;font-weight:500;margin-top:3px}
.sib{background:#fef3e2;border-color:#f3d19b;color:var(--warn)}
.gid{color:#8b95a5;font-variant-numeric:tabular-nums}
.tag.brand{background:#e7efff;border-color:#bcd4ff;color:#1d4ed8;font-weight:700;text-transform:capitalize}
.none{color:var(--dim);font-style:italic;font-size:12.5px;padding:4px 0}
.tag.held{background:#fdeceb;border-color:#f4b5ad;color:#b42318;font-weight:700}
.none.held{color:#b42318;background:#fdeceb;border:1px solid #f4b5ad;border-radius:8px;padding:10px 12px;font-style:normal;font-weight:600;line-height:1.5}
.none.miss{color:#7a5b00;background:#fef7e0;border:1px solid #f2d98a;border-radius:8px;padding:10px 12px;font-style:normal;font-weight:600;line-height:1.5}
.lbl.ctlbl{color:#6941c6;margin-top:14px}
.rv.ctrow{border-left:3px solid #b692f6;background:#faf8ff}
.tag.ct{font-weight:700}
.tag.ct.up{background:#fef3f2;border-color:#fda29b;color:#b42318}
.tag.ct.down{background:#ecfdf3;border-color:#a6f4c5;color:#067647}
</style>
<header>
  <h1>@@SUB@@ · rival review</h1>
  <div class="sub">Each product with what competes with it (different brand · same type/flavour/sugar-tier · pack exact · form). POC.</div>
  <div class="bands">
    <span class="bandpill sz">SIZE band · ±@@DELTA@@%</span>
    <span class="bandpill pr">PRICE tier · ≤ @@PRICEBAND@@×</span>
    <span class="bandsrc">@@BANDSRC@@</span>
    <span class="bandnote">a rival must sit within BOTH bands · a same-product peer beyond the price tier is shown as “different price tier”, never a rival</span>
  </div>
  <div class="sub">Built from <b>@@NLIST@@</b> listings → <b>@@NPROD@@</b> distinct products (<b>@@NDUP@@</b> duplicate listings collapsed — same product on multiple apps).</div>
  <div class="bar">
    <input type="search" id="q" placeholder="search product or rival…">
    <select id="ty"><option value="">all types</option>@@TYPES@@</select>
    <select id="fl"><option value="">all flavours</option>@@FLAVS@@</select>
    <select id="br"><option value="">all brands</option>@@BRANDS@@</select>
    <select id="fm"><option value="">all formats</option>@@FORMS@@</select>
    <select id="pk"><option value="">all packs</option>@@PACKS@@</select>
    <select id="rc"><option value="">any rival count</option><option value="1">has rivals</option><option value="0">no rivals</option></select>
    <select id="st"><option value="">all statuses</option><option value="matched">has rivals</option><option value="uncontested">only you (uncontested)</option><option value="held">form unconfirmed (held)</option><option value="missing-data">missing data (multipack)</option><option value="crosstier">has different price tier</option></select>
    <span class="rng">rivals ≥ <b id="rval">0</b> <input type="range" id="rbar" min="0" max="@@MAXR@@" value="0" step="1"></span>
    <select id="sc"><option value="">siblings + outside</option><option value="out">has an OUTSIDE rival</option><option value="sib">siblings only</option></select>
    <select id="ap"><option value="">any platform</option><option>blinkit</option><option>instamart</option><option>zepto</option></select>
  </div>
  <div class="stats" id="stats"></div>
</header>
<main id="grid"></main>
<script>
const DATA=@@DATA@@;
const $=s=>document.querySelector(s);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function img(u){return u?`<div class="ph"><img src="${u}" loading="lazy" alt=""></div>`:`<div class="ph"><span class="noimg">no photo</span></div>`;}
function prices(s){return (s||'').split('|').map(x=>x.replace(':',' ₹')).join(' · ');}
function mrp(m){return (m&&m!=='')?` <span class="mrp">MRP ₹${m}</span>`:'';}
function card(r){
  const rv = r.rv.length ? r.rv.map(v=>`
    <div class="rv">${img(v.img)}
      <div style="min-width:0;flex:1">
        <div class="rvn">${esc(v.n)}</div>
        <div class="rvm">${esc(v.b)}</div>
        <div class="tags">
          <span class="tag brand">${esc(v.b)}</span>
          <span class="tag">${v.szl}${v.pk>1?' ×'+v.pk:''}</span>
          ${v.ty?`<span class="tag">${esc(v.ty)}</span>`:''}
          ${v.fl?`<span class="tag">${esc(v.fl)}</span>`:''}
          ${v.fm?`<span class="tag">${esc(v.fm)}</span>`:''}
          ${v.sg?`<span class="tag">${esc(v.sg)}</span>`:''}
          <span class="tag">${esc(v.ap)}</span>
          ${v.sc?'<span class="tag sib">same company</span>':''}
        </div>
        <div class="price">${prices(v.pr)}${mrp(v.mrp)}</div>
      </div></div>`).join('')
    : (r.bk==='missing-data'
        ? `<div class="none miss">⚠ MISSING DATA — a multipack / bulk pack whose per-unit size &amp; price cannot be derived reliably from the current scrape (pack structure is captured inconsistently — units land in pack-count for some, baked into the size for others). NOT scored — held here until the pack data is collected correctly.</div>`
        : r.bk==='form-unconfirmed'
          ? `<div class="none held">⚠ Form not confirmed — HELD. We could not read this pack's form (jar / tin / pouch / carton) from its name or photo, so we will NOT guess a rival. Shown separately until the form is confirmed — never mixed, never claimed "only you".</div>`
          : `<div class="none">✓ No direct rival — only you sell this at the same type / flavour / FORM / size / price tier on this shelf. (Other pack forms are tracked separately, per the form rule.)</div>`);
  const ct = r.ct && r.ct.length ? `<div class="lbl ctlbl">⚖ ${r.nct} in a DIFFERENT price tier (not a direct rival — kept visible)</div>` + r.ct.map(v=>`
    <div class="rv ctrow">${img(v.img)}
      <div style="min-width:0;flex:1">
        <div class="rvn">${esc(v.n)}</div>
        <div class="rvm">${esc(v.b)}</div>
        <div class="tags">
          <span class="tag brand">${esc(v.b)}</span>
          <span class="tag">${v.szl}${v.pk>1?' ×'+v.pk:''}</span>
          ${v.fm?`<span class="tag">${esc(v.fm)}</span>`:''}
          <span class="tag ct ${v.tier==='pricier'?'up':'down'}">${v.tier} · ${v.ratio}×</span>
          <span class="tag">${esc(v.ap)}</span>
        </div>
        <div class="price">${prices(v.pr)}</div>
      </div></div>`).join('') : '';
  return `<div class="card">
    <div class="head">${img(r.img)}
      <div style="min-width:0">
        <div class="nm">${esc(r.n)}</div>
        <div class="meta">${esc(r.b)}${r.co?' · '+esc(r.co):''} · <span class="gid">${esc(r.id)}</span> · ${r.nl} listing${r.nl==1?'':'s'} grouped</div>
        <div class="tags">
          <span class="tag brand">${esc(r.b)}</span>
          <span class="tag">${r.szl}${r.pk>1?' ×'+r.pk:''}</span>
          ${r.ty?`<span class="tag">${esc(r.ty)}</span>`:''}
          ${r.fl?`<span class="tag">${esc(r.fl)}</span>`:''}
          ${r.fm?`<span class="tag">${esc(r.fm)}</span>`:''}
          ${r.bk==='form-unconfirmed'?'<span class="tag held">⚠ form unconfirmed</span>':''}
          ${r.sg?`<span class="tag">${esc(r.sg)}</span>`:''}
          <span class="tag">${esc(r.ap)}</span>
        </div>
        <div class="price">${prices(r.pr)}${mrp(r.mrp)}</div>
      </div></div>
    <div class="body"><div class="lbl">${r.nr} rival${r.nr==1?'':'s'}</div>${rv}${ct}</div></div>`;
}
function passes(r){
  const q=$('#q').value.trim().toLowerCase();
  if(q && !(r.n.toLowerCase().includes(q)||r.b.toLowerCase().includes(q)||r.rv.some(v=>v.n.toLowerCase().includes(q))))return false;
  if($('#ty').value && r.ty!==$('#ty').value)return false;
  if($('#fl').value && r.fl!==$('#fl').value)return false;
  if($('#br').value && r.b!==$('#br').value)return false;
  if($('#fm').value && r.fm!==$('#fm').value)return false;
  const pk=$('#pk').value; if(pk){const lbl=(String(r.pk)==='1')?'single':r.pk+'-pack'; if(lbl!==pk)return false;}
  const rc=$('#rc').value; if(rc==='1'&&r.nr===0)return false; if(rc==='0'&&r.nr!==0)return false;
  const st=$('#st').value;
  if(st==='matched'&&r.bk!=='matched')return false;
  if(st==='uncontested'&&r.bk!=='uncontested')return false;
  if(st==='held'&&r.bk!=='form-unconfirmed')return false;
  if(st==='missing-data'&&r.bk!=='missing-data')return false;
  if(st==='crosstier'&&!(r.nct>0))return false;
  if(r.nr < +$('#rbar').value)return false;
  const sc=$('#sc').value;
  if(sc==='out'&&!r.rv.some(v=>!v.sc))return false;
  if(sc==='sib'&&!(r.rv.length&&r.rv.every(v=>v.sc)))return false;
  if($('#ap').value && !r.ap.includes($('#ap').value))return false;
  return true;
}
function render(){
  const vis=DATA.filter(passes);
  $('#grid').innerHTML = vis.length? vis.map(card).join('') : '<div class="none">Nothing matches.</div>';
  const pairs=vis.reduce((a,r)=>a+r.nr,0);
  const held=vis.filter(r=>r.bk==='form-unconfirmed').length;
  const ctp=vis.reduce((a,r)=>a+(r.nct||0),0);
  const unc=vis.filter(r=>r.bk==='uncontested').length;
  const miss=vis.filter(r=>r.bk==='missing-data').length;
  $('#stats').innerHTML=`showing <b>${vis.length}</b> of <b>${DATA.length}</b> products · <b>${pairs}</b> rival pairs · <b>${unc}</b> only-you · <b>${held}</b> held (form) · <b>${miss}</b> missing-data (multipack) · <b>${ctp}</b> cross-tier`;
}
$('#rbar').addEventListener('input',()=>{$('#rval').textContent=$('#rbar').value;});
document.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',render));
render();
</script>
"""
# bands for the header strip (size + price tier + how each was set) — read the shelf's own bands.json
_bp = RP.bands(SUB)
_bands = json.load(open(_bp)) if _bp and os.path.exists(_bp) else {}
_pr = _bands.get("price_ratio", RP.price_ratio(SUB))
_priceband = f"{_pr:g}" if isinstance(_pr, (int, float)) and _pr < 100 else "—"
_src = str(_bands.get("band_source", "formula"))
_bandsrc = "🤖 agent-tuned to this shelf" if _src.startswith("agent") else "📊 data-derived formula"

page = (TEMPLATE.replace("@@SUB@@", html.escape(SUB)).replace("@@DELTA@@", str(round(rj.get("size_delta", 0.15) * 100)))
        .replace("@@PRICEBAND@@", _priceband).replace("@@BANDSRC@@", html.escape(_bandsrc))
        .replace("@@TYPES@@", opts(TYPES, _tc)).replace("@@FLAVS@@", opts(FLAVS, _fc)).replace("@@BRANDS@@", opts(BRANDS, _bc)).replace("@@FORMS@@", opts(FORMS, _fmc)).replace("@@PACKS@@", opts(PACKS, _pkc))
        .replace("@@MAXR@@", str(MAXR)).replace("@@NLIST@@", str(N_LISTINGS)).replace("@@NPROD@@", str(N_PRODUCTS)).replace("@@NDUP@@", str(N_DUP)).replace("@@DATA@@", DATA))
outp = os.path.join(outdir, "RIVAL_REVIEW.html")
open(outp, "w").write(page)
print(f"RIVAL REVIEW · {SUB}: {len(rows)} products · {sum(r['nr'] for r in rows)} rival pairs")
print(f"  → {os.path.relpath(outp, RP.ROOT)}")

# also (re)generate the FILTER PAGE — the foundation view (browse the shelf, NO rivals). Every shelf gets both.
import subprocess
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "make_filter_page.py")],
               env=dict(os.environ, GARUDA_SUBCAT=SUB), capture_output=True)
print(f"  → {os.path.relpath(os.path.join(outdir, 'FILTER_PAGE.html'), RP.ROOT)}  (foundation filter view)")

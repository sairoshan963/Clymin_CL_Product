#!/usr/bin/env python3
"""
Garuda · RIVAL · FILTER PAGE  (the foundation view — browse the shelf, NO rivals)

Replicates the app's own filter experience on our tagged data:
    pick a TYPE / FLAVOUR / BRAND / FORM / PLATFORM (or search) -> see the matching set of listings.
NO rival mapping here — just the items. A rival list is only a filter result (same type+flavour) minus
your own brand, so proving the filter works = proving the segmentation the rivals stand on.

Generic for ANY subcategory (no shelf-specific hardcoding): type titles are auto-cleaned from the label.

Reads:  garuda-rival-intel/<cat>/<sub>/rival_enriched.csv   (Stage 2 output)
Writes: garuda-rival-intel/<cat>/<sub>/FILTER_PAGE.html
Run: GARUDA_SUBCAT=<sub> python3 garuda/src/rival/make_filter_page.py
"""
import json, os, sys, csv, html
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
enr = os.path.join(outdir, "rival_enriched.csv")
if not os.path.exists(enr):
    sys.exit(f"no rival_enriched.csv for {SUB!r} — run stage2_enrich.py first")

# a few nicer soft-drink titles; everything else is auto-cleaned (cow_ghee -> "Cow Ghee")
NICE = {"carbonated_soft_drink": "Soft Drinks", "flavoured_sparkling_drink": "Sparkling Drinks",
        "non_alcoholic_beer_wine": "Non-Alcoholic", "mixer": "Soda & Mixers", "masala_soda": "Masala Soda"}
def title(t):
    return NICE.get(t) or (t or "").replace("_", " ").title()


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
for r in csv.DictReader(open(enr)):
    rows.append({"n": r["name"], "b": r["norm_brand"], "fl": r["flavour"], "ty": title(r["type"]),
                 "fm": r.get("form", ""), "sz": r["qty_ml_or_g"], "szl": RP.size_label(r["qty_ml_or_g"], r.get("qty_unit")), "pk": r["pack_count"],
                 "pr": r.get("price", ""), "app": r["platform"], "img": thumb(r["image_url"])})

DATA = json.dumps(rows, ensure_ascii=False)
TYPES = sorted({r["ty"] for r in rows if r["ty"]});  _tc = Counter(r["ty"] for r in rows if r["ty"])
FLAVS = sorted({r["fl"] for r in rows if r["fl"]});  _fc = Counter(r["fl"] for r in rows if r["fl"])
BRANDS = sorted({r["b"] for r in rows if r["b"]});   _bc = Counter(r["b"] for r in rows if r["b"])
FORMS = sorted({r["fm"] for r in rows if r["fm"]});  _fmc = Counter(r["fm"] for r in rows if r["fm"])
PLATS = sorted({r["app"] for r in rows if r["app"]}); _pc = Counter(r["app"] for r in rows if r["app"])


def opts(vals, counts):
    return "".join(f'<option value="{html.escape(str(v))}">{html.escape(str(v))} ({counts[v]})</option>' for v in vals)


TEMPLATE = """<!doctype html><meta charset="utf-8"><title>Filter · @@SUB@@</title>
<style>
:root{--bg:#0f1115;--card:#171a21;--line:#262b36;--ink:#e8eaed;--dim:#9aa3b2;--accent:#4c8dff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;z-index:9;background:#0f1115ee;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:14px 20px}
h1{margin:0 0 3px;font-size:18px;font-weight:650}
.sub{color:var(--dim);font-size:12px;margin-bottom:12px}
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}
label{font-size:11px;color:var(--dim);display:block;margin-bottom:3px;text-transform:uppercase;letter-spacing:.05em}
.fg{display:flex;flex-direction:column}
select,input{background:#0c0e12;color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px 11px;font-size:13px;min-width:140px}
input[type=search]{min-width:200px}
.clear{background:#20242e;border:1px solid var(--line);color:var(--ink);border-radius:8px;padding:8px 13px;cursor:pointer;font-size:13px}
.clear:hover{border-color:var(--accent)}
.stats{margin-top:12px;font-size:13px;color:var(--dim)}.stats b{color:var(--ink);font-variant-numeric:tabular-nums}
main{padding:18px 20px;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;transition:transform .12s,border-color .12s}
.card:hover{transform:translateY(-2px);border-color:#3a4152}
.ph{height:170px;background:#fff;display:flex;align-items:center;justify-content:center;padding:14px;border-bottom:1px solid var(--line);overflow:hidden}
.ph img{max-width:100%;max-height:100%;object-fit:contain}.noimg{color:#bbb;font-size:11px}
.body{padding:11px 12px 13px}
.nm{font-weight:600;font-size:13px;line-height:1.35;min-height:36px;margin-bottom:2px}
.br{color:var(--dim);font-size:11.5px;margin:3px 0 6px;text-transform:capitalize}
.tags{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:8px}
.tag{background:#20242e;border:1px solid var(--line);border-radius:5px;padding:1px 7px;font-size:10.5px;color:var(--dim)}
.tag.ty{color:#7aa2ff;border-color:#2b3d66}.tag.fm{color:#c084fc;border-color:#4a2f6b}
.price{font-size:16px;font-weight:650;font-variant-numeric:tabular-nums}.app{float:right;font-size:10.5px;color:var(--dim);margin-top:4px}
.none{grid-column:1/-1;text-align:center;color:var(--dim);padding:40px;font-style:italic}
</style>
<header>
  <h1>@@SUB@@ · filter view</h1>
  <div class="sub">Browse the shelf — pick Type / Flavour / Brand / Form / Platform or search. No rivals here, just the items. (POC reference.)</div>
  <div class="bar">
    <div class="fg"><label>Type</label><select id="ty"><option value="">All types</option>@@TYPES@@</select></div>
    <div class="fg"><label>Flavour</label><select id="fl"><option value="">All flavours</option>@@FLAVS@@</select></div>
    <div class="fg"><label>Brand</label><select id="br"><option value="">All brands</option>@@BRANDS@@</select></div>
    <div class="fg"><label>Form</label><select id="fm"><option value="">All forms</option>@@FORMS@@</select></div>
    <div class="fg"><label>Platform</label><select id="ap"><option value="">All apps</option>@@PLATS@@</select></div>
    <div class="fg"><label>Search</label><input type="search" id="q" placeholder="name…"></div>
    <button class="clear" id="clear">Clear</button>
  </div>
  <div class="stats" id="stats"></div>
</header>
<main id="grid"></main>
<script>
const DATA=@@DATA@@;
const $=s=>document.querySelector(s);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function card(r){
  return `<div class="card">
    <div class="ph">${r.img?`<img src="${r.img}" loading="lazy" alt="">`:'<span class="noimg">no photo</span>'}</div>
    <div class="body">
      <div class="nm">${esc(r.n)}</div>
      <div class="br">${esc(r.b)}</div>
      <div class="tags">
        ${r.ty?`<span class="tag ty">${esc(r.ty)}</span>`:''}
        ${r.fl?`<span class="tag">${esc(r.fl)}</span>`:''}
        ${r.fm?`<span class="tag fm">${esc(r.fm)}</span>`:''}
        <span class="tag">${esc(r.szl)}${r.pk>1?' ×'+r.pk:''}</span>
      </div>
      <div class="price">${r.pr?'₹'+r.pr:'—'}<span class="app">${esc(r.app)}</span></div>
    </div></div>`;
}
function passes(r){
  if($('#ty').value && r.ty!==$('#ty').value)return false;
  if($('#fl').value && r.fl!==$('#fl').value)return false;
  if($('#br').value && r.b!==$('#br').value)return false;
  if($('#fm').value && r.fm!==$('#fm').value)return false;
  if($('#ap').value && r.app!==$('#ap').value)return false;
  const q=$('#q').value.trim().toLowerCase();
  if(q && !r.n.toLowerCase().includes(q))return false;
  return true;
}
function render(){
  const vis=DATA.filter(passes);
  $('#grid').innerHTML = vis.length? vis.map(card).join('') : '<div class="none">No products match these filters.</div>';
  const brands=new Set(vis.map(r=>r.b)); const byapp={};
  vis.forEach(r=>{byapp[r.app]=(byapp[r.app]||0)+1;});
  const appstr=['blinkit','instamart','zepto'].filter(a=>byapp[a]).map(a=>`${a} <b>${byapp[a]}</b>`).join(' · ');
  $('#stats').innerHTML = `showing <b>${vis.length}</b> of <b>${DATA.length}</b> listings · <b>${brands.size}</b> brands` + (appstr?`　—　${appstr}`:'');
}
document.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',render));
$('#clear').addEventListener('click',()=>{['#ty','#fl','#br','#fm','#ap','#q'].forEach(s=>$(s).value='');render();});
render();
</script>
"""

page = (TEMPLATE.replace("@@SUB@@", html.escape(SUB))
        .replace("@@TYPES@@", opts(TYPES, _tc)).replace("@@FLAVS@@", opts(FLAVS, _fc))
        .replace("@@BRANDS@@", opts(BRANDS, _bc)).replace("@@FORMS@@", opts(FORMS, _fmc))
        .replace("@@PLATS@@", opts(PLATS, _pc)).replace("@@DATA@@", DATA))
outp = os.path.join(outdir, "FILTER_PAGE.html")
open(outp, "w").write(page)
print(f"FILTER PAGE · {SUB}: {len(rows)} listings · {len(BRANDS)} brands · {len(FLAVS)} flavours · "
      f"{len(TYPES)} types · {len(FORMS)} forms · {len(PLATS)} apps")
print(f"  → {os.path.relpath(outp, RP.ROOT)}")

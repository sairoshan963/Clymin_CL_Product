#!/usr/bin/env python3
"""
Garuda · RIVAL REVIEW PAGE — walk the rival output by eye instead of by CSV.

The CSV is the data; this is the VIEW. One card per product showing its photo, price and attributes,
with its rivals laid out beside it — so "why is this a rival?" is answerable at a glance rather than
by comparing columns across a spreadsheet row.

Deliberately mirrors the mapping engine's super-verify page (filters + live counts + photos), but it
is a SEPARATE file under rival/ — it never touches make_super_verify.py.

Run:  GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/make_rival_review.py
Out:  garuda-intel/<cat>/<sub>/rivals/RIVAL_REVIEW.html   (open in a browser)
"""
import json, os, sys, html, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "garuda", "src"))
import subcategories as SC

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")


# COPIED FROM garuda/src/make_super_verify.py:thumb_url on 2026-07-21 — resync if the original changes.
# (Rival must not import engine modules; they execute on import.)
def thumb_url(u, w=200):
    """Rewrite a CDN image URL to request a ~w px thumbnail. Full images are 250-575 KB; these are
    3-10 KB, so the page loads ~50-100x faster with no local storage."""
    if not u:
        return None
    if "media-assets.swiggy.com" in u and "/upload/" in u:
        return u.replace("/upload/", f"/upload/w_{w},h_{w},c_fit,q_auto,f_auto/", 1)
    if "cdn.zeptonow.com/production/" in u:
        return u.replace("/production/", f"/production/tr:w-{w},h-{w}/", 1)
    if "cdn.grofers.com/" in u:
        return u.replace("cdn.grofers.com/", f"cdn.grofers.com/cdn-cgi/image/width={w},quality=75/", 1)
    return u


# --- photos live on the normalized listings; the rival JSON carries names, so join on name ---
photo, plat_of = {}, {}
for r in json.load(open(os.path.join(SC.out_dir(SUB), "normalized.json"))):
    nm = (r.get("name") or "").strip()
    if nm and r.get("image_url") and nm not in photo:
        photo[nm] = thumb_url(r["image_url"])
        plat_of[nm] = r["platform"]

cat = json.load(open(os.path.join(ROOT, "garuda-intel", "products_global.json")))
cat_dir = next((p["cat"] for p in cat["products"] if p.get("sub") == SUB), "")
outdir = os.path.join(ROOT, "garuda-intel", cat_dir, SUB, "rivals")
rj = json.load(open(os.path.join(outdir, "rivals.json")))

# product name -> photo. The rival file stores the display name ("Thums Up · 750 ml"), the normalized
# file stores the raw app name, so match on the part before the " · " separator.
def pic(name):
    if not name:
        return None
    if name in photo:
        return photo[name]
    base = name.split(" · ")[0].strip()
    for k, v in photo.items():
        if k.startswith(base) or base.startswith(k):
            return v
    return None


rows = []
for p in rj["products"]:
    rows.append({
        "n": p["product"], "b": p["brand"] or "", "co": p["company"] or "",
        "t": p["type"] or "", "f": p["flavour"] or "", "s": p["sugar"] or "",
        "sz": p["size"], "pk": p["pack"], "pr": p["price"], "mrp": p.get("mrp"),
        "ap": p["apps"], "nr": p["n_rivals"], "img": pic(p["product"]),
        "rv": [{"n": v["product"], "b": v["brand"] or "", "co": v["company"] or "",
                "sc": bool(v.get("same_company")), "sz": v["size"], "pk": v["pack"],
                "pr": v["price"], "mrp": v.get("mrp"), "ap": v["apps"],
                "al": v.get("also_listed_as") or [], "img": pic(v["product"])}
               for v in p["rivals"]],
    })

DATA = json.dumps(rows, ensure_ascii=False)
RULES = json.dumps(rj.get("rules", {}), ensure_ascii=False)
TYPES = sorted({r["t"] for r in rows if r["t"]})
FLAVS = sorted({r["f"] for r in rows if r["f"]})

TEMPLATE = """<!doctype html><meta charset="utf-8"><title>Rival review · @@SUB@@</title>
<style>
:root{--bg:#0f1115;--card:#171a21;--line:#262b36;--ink:#e8eaed;--dim:#9aa3b2;--ok:#3fb950;--bad:#f85149;--warn:#d29922}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;z-index:9;background:#0f1115ee;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:12px 18px}
h1{margin:0 0 8px;font-size:17px;font-weight:650}
.sub{color:var(--dim);font-size:12px;margin-bottom:10px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
input,select{background:#0c0e12;color:var(--ink);border:1px solid var(--line);border-radius:7px;padding:7px 10px;font-size:13px}
input[type=search]{min-width:230px}
.stats{display:flex;gap:16px;flex-wrap:wrap;margin-top:10px;font-size:12px;color:var(--dim)}
.stats b{color:var(--ink);font-variant-numeric:tabular-nums}
main{padding:16px 18px;display:flex;flex-direction:column;gap:12px}
.row{background:var(--card);border:1px solid var(--line);border-radius:11px;padding:12px;display:grid;grid-template-columns:300px 1fr;gap:14px}
@media(max-width:900px){.row{grid-template-columns:1fr}}
.me{border-right:1px solid var(--line);padding-right:12px}
@media(max-width:900px){.me{border-right:0;border-bottom:1px solid var(--line);padding:0 0 10px}}
.prod{display:flex;gap:10px}
img{width:62px;height:62px;object-fit:contain;background:#fff;border-radius:8px;flex:none}
.noimg{width:62px;height:62px;border-radius:8px;background:#20242e;display:grid;place-items:center;color:#4b5361;font-size:10px;flex:none}
.nm{font-weight:600;font-size:13px;line-height:1.3}
.meta{color:var(--dim);font-size:11.5px;margin-top:3px}
.tag{display:inline-block;background:#20242e;border:1px solid var(--line);border-radius:5px;padding:1px 6px;margin:2px 3px 0 0;font-size:10.5px;color:var(--dim)}
.price{font-size:16px;font-weight:650;font-variant-numeric:tabular-nums}
.mrp{color:var(--dim);text-decoration:line-through;font-size:11.5px;margin-left:5px}
.rivals{display:flex;flex-direction:column;gap:8px}
.rv{display:flex;gap:10px;align-items:center;background:#12151b;border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.rv img,.rv .noimg{width:44px;height:44px}
.gap{margin-left:auto;text-align:right;font-variant-numeric:tabular-nums;flex:none}
.cheap{color:var(--bad);font-weight:650}.dear{color:var(--ok);font-weight:650}.same{color:var(--dim)}
.none{color:var(--dim);font-style:italic;padding:10px 2px;font-size:12.5px}
.sib{background:#2b2416;border-color:#4a3c1a;color:var(--warn)}
.also{font-size:10.5px;color:var(--dim);margin-top:2px}
.hidden{display:none}
</style>
<header>
  <h1>Rival review · @@SUB@@</h1>
  <div class="sub">Each card = one product and everything the rules say competes with it.
     Rules: @@RULES@@</div>
  <div class="bar">
    <input type="search" id="q" placeholder="search product or rival…">
    <select id="ty"><option value="">all types</option>@@TYPES@@</select>
    <select id="fl"><option value="">all flavours</option>@@FLAVS@@</select>
    <select id="sg"><option value="">all sugar</option><option>regular</option><option>zero</option><option>diet</option><option>light</option></select>
    <select id="rc"><option value="">any rival count</option><option value="0">no rivals</option><option value="1">has rivals</option></select>
    <select id="sc"><option value="">siblings + outside</option><option value="out">has an OUTSIDE rival</option><option value="sib">siblings only</option></select>
    <select id="pg"><option value="">any price gap</option><option value="lo">a rival is CHEAPER</option><option value="hi">I am cheapest</option></select>
    <select id="ap"><option value="">any app</option><option>blinkit</option><option>instamart</option><option>zepto</option></select>
  </div>
  <div class="stats" id="stats"></div>
</header>
<main id="list"></main>
<script>
const DATA=@@DATA@@;
const $=s=>document.querySelector(s);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const rs=v=>v==null?'—':'₹'+v;
function img(u,alt){return u?`<img src="${u}" alt="${esc(alt)}" loading="lazy">`:`<div class="noimg">no&nbsp;photo</div>`;}

function gapOf(me,rv){ if(me.pr==null||rv.pr==null) return null; return rv.pr-me.pr; }

function card(r){
  const rivals = r.rv.length ? r.rv.map(v=>{
    const g=gapOf(r,v);
    const cls = g==null?'same':(g<0?'cheap':(g>0?'dear':'same'));
    const pct = (g!=null&&r.pr)? (100*g/r.pr).toFixed(1)+'%' : '';
    const sign = g>0?'+':'';
    return `<div class="rv">
      ${img(v.img,v.n)}
      <div style="min-width:0">
        <div class="nm">${esc(v.n)}</div>
        <div class="meta">${esc(v.b)}${v.co?' · '+esc(v.co):''} · ${v.sz}${r.sz>999?'':''} · pack ${v.pk} · ${v.ap.join(', ')}</div>
        ${v.sc?'<span class="tag sib">same company</span>':''}
        ${v.al.length?`<div class="also">also listed as: ${v.al.map(esc).join(' · ')}</div>`:''}
      </div>
      <div class="gap">
        <div class="price">${rs(v.pr)}</div>
        <div class="${cls}">${g==null?'':sign+g+' ('+sign+pct+')'}</div>
      </div></div>`;
  }).join('') : `<div class="none">No rival under the current rules — nobody competes with this product on this shelf.</div>`;

  return `<div class="row" data-i="${r._i}">
    <div class="me">
      <div class="prod">${img(r.img,r.n)}
        <div style="min-width:0">
          <div class="nm">${esc(r.n)}</div>
          <div class="meta">${esc(r.b)}${r.co?' · '+esc(r.co):''}</div>
          <div class="price">${rs(r.pr)}${r.mrp&&r.mrp!=r.pr?`<span class="mrp">${rs(r.mrp)}</span>`:''}</div>
        </div></div>
      <div style="margin-top:6px">
        <span class="tag">${r.sz} ${'·'} pack ${r.pk}</span>
        ${r.t?`<span class="tag">${esc(r.t)}</span>`:''}
        ${r.f?`<span class="tag">${esc(r.f)}</span>`:''}
        ${r.s?`<span class="tag">${esc(r.s)}</span>`:''}
        ${r.ap.map(a=>`<span class="tag">${esc(a)}</span>`).join('')}
        <span class="tag">${r.nr} rival${r.nr==1?'':'s'}</span>
      </div>
    </div>
    <div class="rivals">${rivals}</div></div>`;
}

DATA.forEach((r,i)=>r._i=i);

function passes(r){
  const q=$('#q').value.trim().toLowerCase();
  if(q && !(r.n.toLowerCase().includes(q)||r.b.toLowerCase().includes(q)||r.rv.some(v=>v.n.toLowerCase().includes(q))))return false;
  if($('#ty').value && r.t!==$('#ty').value)return false;
  if($('#fl').value && r.f!==$('#fl').value)return false;
  if($('#sg').value && r.s!==$('#sg').value)return false;
  const rc=$('#rc').value;
  if(rc==='0'&&r.nr!==0)return false;
  if(rc==='1'&&r.nr===0)return false;
  const sc=$('#sc').value;
  if(sc==='out'&&!r.rv.some(v=>!v.sc))return false;
  if(sc==='sib'&&!(r.rv.length&&r.rv.every(v=>v.sc)))return false;
  const pg=$('#pg').value;
  if(pg==='lo'&&!r.rv.some(v=>{const g=gapOf(r,v);return g!=null&&g<0;}))return false;
  if(pg==='hi'&&!(r.rv.length&&r.rv.every(v=>{const g=gapOf(r,v);return g!=null&&g>=0;})))return false;
  if($('#ap').value && !r.ap.includes($('#ap').value))return false;
  return true;
}

function render(){
  const vis=DATA.filter(passes);
  $('#list').innerHTML = vis.length? vis.map(card).join('') : '<div class="none">Nothing matches these filters.</div>';
  const pairs=vis.reduce((a,r)=>a+r.nr,0);
  const zero=vis.filter(r=>r.nr===0).length;
  const cheaper=vis.filter(r=>r.rv.some(v=>{const g=gapOf(r,v);return g!=null&&g<0;})).length;
  const sibOnly=vis.filter(r=>r.rv.length&&r.rv.every(v=>v.sc)).length;
  $('#stats').innerHTML =
    `showing <b>${vis.length}</b> of <b>${DATA.length}</b> products`
   +` · <b>${pairs}</b> rival pairs`
   +` · <b>${zero}</b> with no rival`
   +` · <b>${cheaper}</b> undercut by a rival`
   +` · <b>${sibOnly}</b> siblings only`;
}
document.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',render));
render();
</script>
"""

page = (TEMPLATE
        .replace("@@SUB@@", html.escape(SUB))
        .replace("@@RULES@@", html.escape(str(rj.get("rules", {}))))
        .replace("@@TYPES@@", "".join(f"<option>{html.escape(t)}</option>" for t in TYPES))
        .replace("@@FLAVS@@", "".join(f"<option>{html.escape(f)}</option>" for f in FLAVS))
        .replace("@@DATA@@", DATA))

outp = os.path.join(outdir, "RIVAL_REVIEW.html")
open(outp, "w").write(page)
withpic = sum(1 for r in rows if r["img"])
print(f"RIVAL REVIEW · {SUB}: {len(rows)} products · {sum(r['nr'] for r in rows)} rival pairs")
print(f"  photos resolved: {withpic}/{len(rows)} products")
print(f"  → {os.path.relpath(outp, ROOT)}")

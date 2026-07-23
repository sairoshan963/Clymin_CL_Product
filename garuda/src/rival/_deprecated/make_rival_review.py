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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP           # OUR config — zero engine imports (isolation rule)

ROOT = RP.ROOT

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


# Photos arrive already resolved on the rival data, keyed by (platform, source_id) upstream in
# rival_map. The old name-guessing layer here is DELETED — it produced 0 exact matches out of 314
# and put Diet Coke's photo on Coca-Cola 750ml. Names are not identities.
cat_dir = RP._cat_of(SUB)
outdir = RP.rivals_dir(SUB)
rj = json.load(open(os.path.join(outdir, "rivals.json")))

rows = []
for p in rj["products"]:
    rows.append({
        "n": p["product"], "b": p["brand"] or "", "co": p["company"] or "",
        "t": p["type"] or "", "f": p["flavour"] or "", "s": p["sugar"] or "",
        "sz": p["size"], "pk": p["pack"], "pr": p["price"], "mrp": p.get("mrp"),
        "ap": p["apps"], "nr": p["n_rivals"], "img": thumb_url(p.get("image_url")),
        "fm": p.get("form") or "", "fs": p.get("form_source") or "",
        "rv": [{"n": v["product"], "b": v["brand"] or "", "co": v["company"] or "",
                "t": v.get("type") or "", "f": v.get("flavour") or "", "s": v.get("sugar") or "",
                "sc": bool(v.get("same_company")), "sz": v["size"], "pk": v["pack"],
                "pr": v["price"], "mrp": v.get("mrp"), "ap": v["apps"],
                "al": v.get("also_listed_as") or [], "img": thumb_url(v.get("image_url")),
                "fm": v.get("form") or ""}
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
main{padding:16px 18px;display:grid;grid-template-columns:repeat(auto-fill,minmax(460px,1fr));gap:18px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;
      box-shadow:0 1px 3px #0006,0 8px 24px #0003;transition:transform .12s ease,border-color .12s ease}
.card:hover{transform:translateY(-2px);border-color:#3a4152}
.head{padding:18px;display:flex;gap:16px;border-bottom:1px solid var(--line);background:#1b1f28}
.body{padding:13px 15px 16px;display:flex;flex-direction:column;gap:10px}
img{width:120px;height:120px;object-fit:contain;background:#fff;border-radius:11px;flex:none}
.noimg{width:120px;height:120px;border-radius:11px;background:#20242e;display:grid;place-items:center;color:#4b5361;font-size:10px;flex:none}
.nm{font-weight:600;font-size:15px;line-height:1.35}
.meta{color:var(--dim);font-size:12.5px;margin-top:4px}
.tag{display:inline-block;background:#20242e;border:1px solid var(--line);border-radius:6px;padding:2px 8px;margin:4px 4px 0 0;font-size:11.5px;color:var(--dim)}
.price{font-size:20px;font-weight:650;font-variant-numeric:tabular-nums}
.mrp{color:var(--dim);text-decoration:line-through;font-size:11.5px;margin-left:5px}
.lbl{font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--dim);margin:2px 0 1px}
.rv{display:flex;gap:13px;align-items:flex-start;background:#12151b;border:1px solid var(--line);border-radius:11px;padding:11px 12px}
.rv img,.rv .noimg{width:84px;height:84px;border-radius:9px}
.rp{margin-left:auto;text-align:right;flex:none;font-variant-numeric:tabular-nums}
.none{color:var(--dim);font-style:italic;font-size:12px;padding:4px 2px}
.sib{background:#2b2416;border-color:#4a3c1a;color:var(--warn)}
.fmt{background:#16261f;border-color:#1f4a33;color:#3fb950}
.nof{background:#2a1a1a;border-color:#4a2020;color:#c96}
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
    <select id="fmf"><option value="">any format</option><option>can</option><option>bottle</option><option value="?">format UNKNOWN</option></select>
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

function card(r){
  const rivals = r.rv.length ? r.rv.map(v=>`
      <div class="rv">
        ${img(v.img,v.n)}
        <div style="min-width:0">
          <div class="nm">${esc(v.n)}</div>
          <div class="meta">${esc(v.b)}${v.co?' · '+esc(v.co):''}</div>
          <div class="price">${rs(v.pr)}${v.mrp&&v.mrp!=v.pr?`<span class="mrp">${rs(v.mrp)}</span>`:''}</div>
          <div>
            <span class="tag">${v.sz} · pack ${v.pk}</span>
            ${v.t?`<span class="tag">${esc(v.t)}</span>`:''}
            ${v.f?`<span class="tag">${esc(v.f)}</span>`:''}
            ${v.s?`<span class="tag">${esc(v.s)}</span>`:''}
            ${v.fm?`<span class="tag fmt">${esc(v.fm)}</span>`:'<span class="tag nof">form ?</span>'}
            ${v.ap.map(a=>`<span class="tag">${esc(a)}</span>`).join('')}
            ${v.sc?'<span class="tag sib">same company</span>':''}
          </div>
          ${v.al.length?`<div class="also">also listed as: ${v.al.map(esc).join(' · ')}</div>`:''}
        </div>
      </div>`).join('')
    : `<div class="none">No rival under the current rules — nobody competes with this product on this shelf.</div>`;

  return `<div class="card">
    <div class="head">
      ${img(r.img,r.n)}
      <div style="min-width:0">
        <div class="nm">${esc(r.n)}</div>
        <div class="meta">${esc(r.b)}${r.co?' · '+esc(r.co):''}</div>
        <div class="price">${rs(r.pr)}${r.mrp&&r.mrp!=r.pr?`<span class="mrp">${rs(r.mrp)}</span>`:''}</div>
        <div>
          <span class="tag">${r.sz} · pack ${r.pk}</span>
          ${r.t?`<span class="tag">${esc(r.t)}</span>`:''}
          ${r.f?`<span class="tag">${esc(r.f)}</span>`:''}
          ${r.s?`<span class="tag">${esc(r.s)}</span>`:''}
          ${r.fm?`<span class="tag fmt">${esc(r.fm)}</span>`:'<span class="tag nof">form ?</span>'}
          ${r.ap.map(a=>`<span class="tag">${esc(a)}</span>`).join('')}
        </div>
      </div>
    </div>
    <div class="body">
      <div class="lbl">${r.nr} rival${r.nr==1?'':'s'}</div>
      ${rivals}
    </div></div>`;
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
  const ff=$('#fmf').value;
  if(ff==='?'&&r.fm)return false;
  if(ff&&ff!=='?'&&r.fm!==ff)return false;
  if($('#ap').value && !r.ap.includes($('#ap').value))return false;
  return true;
}

function render(){
  const vis=DATA.filter(passes);
  $('#list').innerHTML = vis.length? vis.map(card).join('') : '<div class="none">Nothing matches these filters.</div>';
  const pairs=vis.reduce((a,r)=>a+r.nr,0);
  const zero=vis.filter(r=>r.nr===0).length;
  const sibOnly=vis.filter(r=>r.rv.length&&r.rv.every(v=>v.sc)).length;
  const noform=vis.filter(r=>!r.fm).length;
  $('#stats').innerHTML =
    `showing <b>${vis.length}</b> of <b>${DATA.length}</b> products`
   +` · <b>${pairs}</b> rival pairs`
   +` · <b>${zero}</b> with no rival`
   +` · <b>${sibOnly}</b> siblings only`
   +` · <b>${noform}</b> format unknown`;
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

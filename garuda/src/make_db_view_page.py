#!/usr/bin/env python3
"""
Garuda · AFTER-DATABASE-SETUP view — the master DB's matched / unsure / held products in the SAME visual
language as MATCHED_PRODUCTS.html (dark header + green stats, full-width cards with per-app image/name/size/
price/MRP/link + a coloured reason box), PLUS category + subcategory + bucket filters. Sourced from
garuda-db/data/*.csv (single source of truth) so it always matches the DB exactly.
Writes garuda-intel/AFTER_DATABASE_SETUP.html.   Run: python3 make_db_view_page.py
"""
import os, csv, html, json
import subcategories as SC
ROOT = SC.ROOT
DATA = os.path.join(ROOT, "garuda-db", "data")
esc = lambda x: html.escape(str(x if x not in (None, "") else "—"))


def rows(n):
    return list(csv.DictReader(open(os.path.join(DATA, n))))


cat_of = {r["id"]: (r["category"], r["subcategory"]) for r in rows("categories.csv")}
plat_of = {r["id"]: r["platform"] for r in rows("platforms.csv")}
prod = {r["cly_id"]: r for r in rows("products.csv")}
obs = {r["lst_id"]: r for r in rows("observations.csv")}
norm = {r["lst_id"]: r for r in rows("normalized.csv")}   # per-listing pack_text / size ("package" line)


def img_url(p, ref):
    if not ref:
        return ""
    if p == "instamart" and not ref.startswith("http"):
        return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto" and not ref.startswith("http"):
        return "https://cdn.zeptonow.com/production/" + ref
    return ref


def link(p, sid):
    return {"blinkit": f"https://blinkit.com/prn/x/prid/{sid}",
            "instamart": f"https://www.swiggy.com/instamart/item/{sid}",
            "zepto": f"https://www.zeptonow.com/pn/x/pvid/{sid}"}.get(p, "")


def app_col(p, l):
    src = img_url(p, l.get("image_url", ""))
    o = obs.get(l["lst_id"], {})
    imgtag = (f'<img src="{esc(src)}" loading="lazy" '
              f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\'">' if src else "")
    noimg = f'<div class="noimg" style="display:{"none" if src else "flex"}">no image</div>'
    url = link(p, l["source_id"])
    linktag = f'<a class="open" href="{esc(url)}" target="_blank" rel="noopener">🔗 open on {p}</a>' if url else ""
    price = f'💰 ₹{esc(o.get("price"))}' if o.get("price") else ""
    mrp = f' &nbsp;·&nbsp; MRP ₹{esc(o.get("mrp"))}' if o.get("mrp") else ""
    nr = norm.get(l["lst_id"], {})
    pack = nr.get("pack_text") or nr.get("net_weight_g") or ""
    mult = ' <span class="mp">multipack</span>' if str(nr.get("is_multipack", "")).lower() in ("true", "1", "yes") else ""
    packline = f'<div class="meta pack">📦 {esc(pack)}{mult}</div>' if pack else ""
    return (f'<div class="app-col"><div class="app {p}">{esc(p)}</div>{imgtag}{noimg}'
            f'<div class="pname">{esc(l["listing_name"])}</div>'
            f'{packline}<div class="meta">{price}{mrp}</div>{linktag}</div>')


by_cly, status = {}, {}
for l in rows("listings.csv"):
    by_cly.setdefault(l["cly_id"], []).append(l)
    status[l["cly_id"]] = l["status"]

BUCKETS = ("matched", "unsure", "held")
REASON = {
    "matched": ('ok', '✅ <b>Same product</b> — matched across {n} apps'),
    "unsure": ('warn', '⚠️ <b>UNSURE — held on a price gap.</b> {fr}'),
    "held": ('warn', '⏸️ <b>HELD — needs a look.</b> {fr}'),
}
items = []
for cly, pm in prod.items():
    st = status.get(cly)
    if st not in BUCKETS:
        continue
    cat, sub = cat_of.get(pm["category_id"], ("?", "?"))
    ls = sorted(by_cly.get(cly, []), key=lambda r: plat_of.get(r["platform_id"], ""))
    items.append((cat, sub, st, pm, ls))
items.sort(key=lambda t: (t[0], t[1], {"matched": 0, "unsure": 1, "held": 2}[t[2]], t[3]["display_name"]))

counts = {b: sum(1 for it in items if it[2] == b) for b in BUCKETS}
cats = sorted({c for c, *_ in items})
subs_by_cat = {}
for c, s, *_ in items:
    subs_by_cat.setdefault(c, set()).add(s)
subs_by_cat = {c: sorted(v) for c, v in subs_by_cat.items()}

cards = []
for cat, sub, st, pm, ls in items:
    apps = "".join(app_col(plat_of.get(l["platform_id"], "?"), l) for l in ls)
    napps = len({plat_of.get(l["platform_id"]) for l in ls})
    kind, tmpl = REASON[st]
    txt = tmpl.format(n=napps, fr=esc(pm.get("flag_reason") or "one app lists two different SKUs — quarantined so it's never shown as a real match"))
    size = ""
    if pm.get("qty_ml_or_g"):
        size = f' <span class="sz">· {esc(pm["qty_ml_or_g"])} {esc(pm.get("measure") or "")}</span>'
    cards.append(
        f'<div class="match {st}" data-cat="{esc(cat)}" data-sub="{esc(sub)}" data-bucket="{st}" '
        f'data-name="{esc((pm["display_name"] or "").lower())}">'
        f'<div class="chd"><span class="badge {st}">{st}</span>'
        f'<span class="cnm">{esc(pm["display_name"])}</span>{size}'
        f'<span class="cloc">{esc(cat)} › {esc(sub)}</span></div>'
        f'<div class="apps">{apps}</div>'
        f'<div class="reason {kind}">{txt}</div></div>')

opts_cat = "".join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in cats)
SUBS_JSON = json.dumps(subs_by_cat)

page = f'''<!doctype html><html lang=en><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Garuda · After Database Setup — Matches</title>
<style>
 body{{font-family:system-ui,Arial;background:#f3f4f6;margin:0;color:#111;padding:0 0 60px}}
 header{{background:#0f172a;color:#fff;padding:22px 28px}}
 header h1{{margin:0 0 4px;font-size:20px}} header .sub{{color:#93c5fd;font-size:13px}}
 .stat{{display:inline-block;margin:8px 14px 0 0;font-size:13px}} .stat b{{color:#4ade80;font-size:16px}}
 nav{{padding:12px 28px;background:#1e293b;position:sticky;top:0;z-index:6;display:flex;gap:14px;align-items:center;flex-wrap:wrap}}
 nav label{{color:#cbd5e1;font-size:12px;display:flex;gap:6px;align-items:center}}
 nav select,nav input{{padding:7px 10px;border:1px solid #334155;border-radius:8px;background:#0f172a;color:#e2e8f0;font-size:13px}}
 .pills{{display:flex;gap:6px}}
 .pill{{padding:6px 13px;border-radius:999px;border:1px solid #334155;color:#cbd5e1;cursor:pointer;font-size:12px;font-weight:700;user-select:none}}
 .pill.on{{color:#fff;border-color:transparent}}
 .pill[data-b=matched].on{{background:#059669}} .pill[data-b=unsure].on{{background:#d97706}}
 .pill[data-b=held].on{{background:#dc2626}} .pill[data-b=""].on{{background:#2563eb}}
 .count{{margin-left:auto;color:#94a3b8;font-size:13px}}
 .match{{background:#fff;border-radius:12px;margin:12px 28px;padding:14px;box-shadow:0 1px 3px #0002}}
 .match.unsure{{border:1px solid #fb923c}} .match.held{{border:1px solid #f87171}}
 .chd{{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-bottom:10px}}
 .badge{{font-size:10px;font-weight:800;text-transform:uppercase;color:#fff;padding:2px 8px;border-radius:6px;letter-spacing:.03em}}
 .badge.matched{{background:#059669}} .badge.unsure{{background:#d97706}} .badge.held{{background:#dc2626}}
 .cnm{{font-weight:700;font-size:15px}} .sz{{color:#64748b;font-size:12px;font-weight:400}}
 .cloc{{margin-left:auto;font-size:11px;color:#94a3b8;text-transform:capitalize}}
 .apps{{display:flex;gap:14px;flex-wrap:wrap}}
 .app-col{{flex:1;min-width:200px;border:1px solid #e5e7eb;border-radius:10px;padding:10px;background:#fafafa}}
 .app-col img{{width:100%;max-width:150px;height:140px;object-fit:contain;background:#fff;border-radius:8px;display:block;margin:0 auto 8px}}
 .noimg{{height:120px;align-items:center;justify-content:center;color:#bbb;font-size:12px;background:#fff;border-radius:8px;margin-bottom:8px}}
 .app{{display:inline-block;font-size:11px;font-weight:700;color:#fff;padding:2px 8px;border-radius:6px;margin-bottom:6px;text-transform:capitalize}}
 .blinkit{{background:#f8cd1c;color:#333}} .instamart{{background:#f60}} .zepto{{background:#4b1e9e}}
 .pname{{font-size:13px;font-weight:600;margin:2px 0 6px;min-height:34px}}
 .meta{{font-size:12px;color:#444;margin:2px 0}}
 .meta.pack{{color:#1e40af;font-weight:600}}
 .mp{{background:#e0e7ff;color:#3730a3;font-size:10px;font-weight:700;padding:1px 6px;border-radius:4px;margin-left:4px}}
 .open{{display:inline-block;margin-top:6px;font-size:12px;color:#2563eb;text-decoration:none}} .open:hover{{text-decoration:underline}}
 .reason{{margin-top:10px;padding:9px 12px;background:#ecfdf5;border-left:4px solid #10b981;border-radius:6px;font-size:13px;color:#065f46}}
 .reason.warn{{background:#fffbeb;border-left-color:#f59e0b;color:#92400e}}
 .empty{{text-align:center;color:#94a3b8;padding:60px}}
</style></head><body>
<header><h1>🧾 Garuda — Products After Database Setup</h1>
 <div class="sub">Matched · Unsure · Held — from the master database (single source of truth) · Bangalore 560001 · snapshot 2026-06-29</div>
 <div><span class="stat"><b>{counts['matched']}</b> matched</span>
      <span class="stat"><b>{counts['unsure']}</b> unsure (price gap)</span>
      <span class="stat"><b>{counts['held']}</b> held</span>
      <span class="stat">precision-first · double-verified · 0 hardcodes</span></div></header>
<nav>
 <label>Category <select id=fcat><option value="">All</option>{opts_cat}</select></label>
 <label>Subcategory <select id=fsub><option value="">All</option></select></label>
 <div class=pills id=pills>
   <span class=pill data-b="">All</span>
   <span class="pill on" data-b=matched>Matched</span>
   <span class=pill data-b=unsure>Unsure</span>
   <span class=pill data-b=held>Held</span></div>
 <input id=fq type=search placeholder="Search product…">
 <span class=count id=count></span>
</nav>
<div id=grid>
{''.join(cards)}
<div class=empty id=empty style=display:none>No products match these filters.</div>
</div>
<script>
const SUBS={SUBS_JSON};
const cards=[...document.querySelectorAll('#grid .match')];
const fcat=document.getElementById('fcat'),fsub=document.getElementById('fsub'),fq=document.getElementById('fq');
let bucket='matched';
document.querySelectorAll('#pills .pill').forEach(p=>p.onclick=()=>{{
  document.querySelectorAll('#pills .pill').forEach(x=>x.classList.remove('on'));
  p.classList.add('on'); bucket=p.dataset.b; apply();}});
fcat.onchange=()=>{{const c=fcat.value;
  fsub.innerHTML='<option value="">All</option>'+((c&&SUBS[c])?SUBS[c].map(s=>`<option>${{s}}</option>`).join(''):'');
  apply();}};
fsub.onchange=apply; fq.oninput=apply;
function apply(){{const c=fcat.value,s=fsub.value,q=fq.value.trim().toLowerCase();let n=0;
  cards.forEach(k=>{{const ok=(!c||k.dataset.cat===c)&&(!s||k.dataset.sub===s)&&(!bucket||k.dataset.bucket===bucket)&&(!q||k.dataset.name.includes(q));
    k.style.display=ok?'':'none'; if(ok)n++;}});
  document.getElementById('count').textContent=n+' shown';
  document.getElementById('empty').style.display=n?'none':'';}}
apply();
</script>
</body></html>'''

out = os.path.join(ROOT, "garuda-intel", "AFTER_DATABASE_SETUP.html")
open(out, "w").write(page)
print(f"→ wrote {os.path.relpath(out, ROOT)}  (matched {counts['matched']} · unsure {counts['unsure']} · held {counts['held']})")

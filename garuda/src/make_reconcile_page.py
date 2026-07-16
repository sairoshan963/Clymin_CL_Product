#!/usr/bin/env python3
"""
Garuda · MATCH RECONCILIATION page — every OLD certified match (the ~587) and what it became in the
corrected master DB (matched / held / unsure / split), in the SAME card style as MATCHED_PRODUCTS.html:
per-app image + name + price + link, with a status badge and the reason it changed. One scrollable page,
grouped by outcome, so the 587→372 change is fully auditable by eye.
Run: python3 make_reconcile_page.py  → garuda-intel/MATCH_RECONCILE.html
"""
import json, os, csv, html
import subcategories as SC

ROOT = SC.ROOT
DATA = os.path.join(ROOT, "garuda-db", "data")
CATS = ["cold-drinks-juices", "biscuits", "chips-namkeen", "chocolates", "tea-coffee"]


def esc(x): return html.escape(str(x if x is not None else "—"))
def rows(name):
    p = os.path.join(DATA, name); return list(csv.DictReader(open(p))) if os.path.exists(p) else []

def img_url(p, ref):
    if not ref: return ""
    ref = str(ref)
    if p == "blinkit":   return ref if ref.startswith("http") else ""
    if p == "instamart": return ref if ref.startswith("http") else "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""
def link(p, sid):
    sid = str(sid)
    return {"blinkit": f"https://blinkit.com/prn/x/prid/{sid}",
            "instamart": f"https://www.swiggy.com/instamart/item/{sid}",
            "zepto": f"https://www.zeptonow.com/pn/x/pvid/{sid}"}.get(p, "")
def app_col(p, sid, r):
    src = img_url(p, r.get("image_url"))
    imgtag = f'<img src="{esc(src)}" loading="lazy" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\'">' if src else ""
    noimg = f'<div class="noimg" style="display:{"none" if src else "flex"}">no image</div>'
    url = link(p, sid)
    linktag = f'<a class="open" href="{esc(url)}" target="_blank" rel="noopener">🔗 open on {p}</a>' if url else ""
    return f'''<div class="app-col"><div class="app {p}">{p}</div>{imgtag}{noimg}
      <div class="pname">{esc(r.get("name",""))}</div>
      <div class="meta">⚖️ {esc(r.get("pack_text") or r.get("net_weight_g"))}</div>
      <div class="meta">💰 ₹{esc(r.get("price"))} · MRP ₹{esc(r.get("mrp"))}</div>{linktag}</div>'''

# DB maps
plat = {r["id"]: r["platform"] for r in rows("platforms.csv")}
lst2cly, statusof = {}, {}
for l in rows("listings.csv"):
    lst2cly[(plat[l["platform_id"]], l["source_id"])] = l["cly_id"]
    statusof[l["cly_id"]] = l["status"]
prod = {r["cly_id"]: r for r in rows("products.csv")}

BADGE = {"matched":"matched","held":"held","unsure":"unsure","split":"split","single":"single"}
by_outcome = {k: [] for k in BADGE}

for cat in CATS:
    for sub in sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat):
        D = SC.out_dir(sub)
        sg = os.path.join(D, "_shown_groups.json")
        if not os.path.exists(sg): continue
        idx = {}
        for p in ("blinkit","instamart","zepto"):
            f = os.path.join(D, f"{p}_clean.json")
            if os.path.exists(f):
                for r in json.load(open(f)): idx[(p, str(r["source_id"]))] = r
        for g in json.load(open(sg)):
            if len(g) < 2: continue
            recs = [(p, str(sid), idx.get((p, str(sid)), {})) for p, sid in g]
            clys = sorted({lst2cly.get((p, str(sid))) for p, sid in g if lst2cly.get((p, str(sid)))})
            if len(clys) == 1:
                c = clys[0]; outcome = statusof.get(c, "single")
                pm = prod.get(c, {})
                if outcome == "matched":
                    why = f'✅ Still one product across {len({p for p,_,_ in recs})} apps — <b>{esc(pm.get("display_name",""))}</b>'
                elif outcome == "held":
                    why = f'⏸️ <b>HELD</b> (not shown): {esc(pm.get("flag_reason") or "over-grouped / doubtful bundle")} · product: {esc(pm.get("display_name",""))}'
                elif outcome == "unsure":
                    why = f'⚠️ <b>UNSURE</b> — big cross-app price gap · product: {esc(pm.get("display_name",""))}'
                else:
                    why = f'▫️ ended as <b>single</b> (one app) · {esc(pm.get("display_name",""))}'
            else:
                outcome = "split"
                names = " ⟂ ".join(esc(prod.get(c, {}).get("display_name","?")) for c in clys)
                why = f'🔀 <b>SPLIT</b> — this certified pair ended as {len(clys)} different products: {names}'
            apps = "".join(app_col(p, sid, r) for p, sid, r in recs)
            card = f'<div class="match {outcome}"><div class="apps">{apps}</div><div class="reason {outcome}">{why}</div></div>'
            by_outcome[outcome].append((cat, sub, card))

SECT = [("matched","#065f46","#10b981","✅ Still MATCHED"),
        ("held","#92400e","#f59e0b","⏸️ Moved to HELD (over-grouped / doubtful — not shown)"),
        ("unsure","#9a3412","#fb923c","⚠️ UNSURE (big price gap)"),
        ("split","#991b1b","#ef4444","🔀 SPLIT (ended as different products)"),
        ("single","#334155","#64748b","▫️ Ended SINGLE")]
total = sum(len(v) for v in by_outcome.values())
nav = " ".join(f'<a href="#{k}" style="color:{c2}">{lbl.split(" ",1)[1] if " " in lbl else lbl} ({len(by_outcome[k])})</a>' for k,c1,c2,lbl in SECT if by_outcome[k])
body = ""
for k, c1, c2, lbl in SECT:
    items = by_outcome[k]
    if not items: continue
    body += f'<h2 id="{k}" style="color:{c1};border-color:{c2}">{lbl} <span class="cnt">{len(items)} of {total}</span></h2>'
    cur = None
    for cat, sub, card in items:
        if (cat, sub) != cur:
            cur = (cat, sub); body += f'<h3>{cat} · {sub}</h3>'
        body += card

out = os.path.join(ROOT, "garuda-intel", "MATCH_RECONCILE.html")
open(out, "w").write(f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Garuda · Match Reconciliation (587 → 372)</title>
<style>
 body{{font-family:system-ui,Arial;background:#f3f4f6;margin:0;color:#111;padding:0 0 60px}}
 header{{background:#0f172a;color:#fff;padding:22px 28px;position:sticky;top:0;z-index:5}}
 header h1{{margin:0 0 4px;font-size:20px}} header .sub{{color:#93c5fd;font-size:13px}}
 .stat{{display:inline-block;margin:8px 14px 0 0;font-size:13px}} .stat b{{color:#4ade80;font-size:16px}}
 nav{{padding:10px 28px;background:#1e293b;position:sticky;top:78px;z-index:4;overflow-x:auto;white-space:nowrap}}
 nav a{{font-size:12px;margin-right:14px;text-decoration:none}}
 .filters{{padding:10px 28px;background:#0b1220;position:sticky;top:118px;z-index:4;white-space:nowrap;overflow-x:auto}}
 .fpill{{display:inline-block;border:1px solid #334155;background:#1e293b;color:#cbd5e1;border-radius:20px;padding:5px 13px;margin-right:8px;font-size:12px;cursor:pointer;user-select:none}}
 .fpill.on{{background:#e2e8f0;color:#0f172a;border-color:#e2e8f0;font-weight:600}}
 .fpill b{{font-variant-numeric:tabular-nums}}
 h2{{margin:26px 28px 8px;font-size:17px;border-bottom:2px solid;padding-bottom:6px}}
 h2 .cnt{{font-size:12px;color:#64748b;font-weight:400}}
 h3{{margin:12px 28px 4px;color:#475569;font-size:13px;text-transform:capitalize}}
 .match{{background:#fff;border-radius:12px;margin:10px 28px;padding:12px;box-shadow:0 1px 3px #0002}}
 .match.held{{border:1px solid #f59e0b}} .match.unsure{{border:1px solid #fb923c}} .match.split{{border:1px solid #ef4444}}
 .apps{{display:flex;gap:12px;flex-wrap:wrap}}
 .app-col{{flex:1;min-width:190px;border:1px solid #e5e7eb;border-radius:10px;padding:10px;background:#fafafa}}
 .app-col img{{width:100%;max-width:140px;height:130px;object-fit:contain;background:#fff;border-radius:8px;display:block;margin:0 auto 8px}}
 .noimg{{height:110px;align-items:center;justify-content:center;color:#bbb;font-size:12px;background:#fff;border-radius:8px;margin-bottom:8px}}
 .app{{display:inline-block;font-size:11px;font-weight:700;color:#fff;padding:2px 8px;border-radius:6px;margin-bottom:6px;text-transform:capitalize}}
 .blinkit{{background:#f8cd1c;color:#333}} .instamart{{background:#f60}} .zepto{{background:#4b1e9e}}
 .pname{{font-size:13px;font-weight:600;margin:2px 0 6px;min-height:34px}} .meta{{font-size:12px;color:#444;margin:2px 0}}
 .open{{display:inline-block;margin-top:6px;font-size:12px;color:#2563eb;text-decoration:none}}
 .reason{{margin-top:10px;padding:9px 12px;border-radius:6px;font-size:13px}}
 .reason.matched{{background:#ecfdf5;border-left:4px solid #10b981;color:#065f46}}
 .reason.held{{background:#fffbeb;border-left:4px solid #f59e0b;color:#92400e}}
 .reason.unsure{{background:#fff7ed;border-left:4px solid #fb923c;color:#9a3412}}
 .reason.split{{background:#fef2f2;border-left:4px solid #ef4444;color:#991b1b}}
 .reason.single{{background:#f1f5f9;border-left:4px solid #64748b;color:#334155}}
</style></head><body>
<header><h1>🔎 Garuda — Match Reconciliation · the 587 → 372 audit</h1>
 <div class="sub">Every OLD certified match, and exactly what it became in the corrected master DB. Click a section to jump.</div>
 <div><span class="stat"><b>{total}</b> old certified matches</span>
      <span class="stat"><b>{len(by_outcome["matched"])}</b> still matched</span>
      <span class="stat"><b>{len(by_outcome["held"])}</b> held</span>
      <span class="stat"><b>{len(by_outcome["unsure"])}</b> unsure</span>
      <span class="stat"><b>{len(by_outcome["split"])}</b> split</span></div></header>
<nav>{nav}</nav>
<div class="filters">
  <span class="fpill on" data-f="all">All <b>{total}</b></span>
  <span class="fpill" data-f="matched">✅ Matched <b>{len(by_outcome["matched"])}</b></span>
  <span class="fpill" data-f="held">⏸️ Held <b>{len(by_outcome["held"])}</b></span>
  <span class="fpill" data-f="unsure">⚠️ Unsure <b>{len(by_outcome["unsure"])}</b></span>
  <span class="fpill" data-f="split">🔀 Split <b>{len(by_outcome["split"])}</b></span>
  <span class="fpill" data-f="single">▫️ Single <b>{len(by_outcome["single"])}</b></span>
</div>
{body}
<script>
const pills=[...document.querySelectorAll(".fpill")];
function hasVis(h,stop){{let n=h.nextElementSibling;
  while(n&&!stop.includes(n.tagName)){{if(n.classList&&n.classList.contains("match")&&n.style.display!=="none")return true;n=n.nextElementSibling;}}return false;}}
function apply(f){{
  document.querySelectorAll(".match").forEach(c=>{{c.style.display=(f==="all"||c.classList.contains(f))?"":"none";}});
  document.querySelectorAll("h3").forEach(h=>h.style.display=hasVis(h,["H2","H3"])?"":"none");
  document.querySelectorAll("h2").forEach(h=>h.style.display=hasVis(h,["H2"])?"":"none");
}}
pills.forEach(p=>p.onclick=()=>{{pills.forEach(x=>x.classList.remove("on"));p.classList.add("on");apply(p.dataset.f);
  window.scrollTo({{top:0,behavior:"instant"}});}});
</script>
</body></html>''')
print(f"→ {out}  ({total} old matches: " + " · ".join(f'{k}={len(v)}' for k,v in by_outcome.items() if v) + ")")

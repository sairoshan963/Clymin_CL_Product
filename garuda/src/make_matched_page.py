#!/usr/bin/env python3
"""
Garuda · build the "ALL MATCHED PRODUCTS" verification page for ANY category (with LINKS).
Every SHOWN match: per-app details (name/brand/size/MRP/price/picture) + a clickable LINK +
the REASON it matched + HOW verified. Saves ONE scrollable HTML in the category folder.
Run: GARUDA_CATEGORY=biscuits python3 make_matched_page.py    (default: cold-drinks-juices)
"""
import json, os, html
import subcategories as SC

CATEGORY = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]

def img_url(p, ref):
    if not ref: return ""
    ref = str(ref)
    if p == "blinkit":   return ref if ref.startswith("http") else ""
    if p == "instamart": return ref if ref.startswith("http") else "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""

def link(p, sid):
    sid = str(sid)
    return {"blinkit":   f"https://blinkit.com/prn/x/prid/{sid}",
            "instamart": f"https://www.swiggy.com/instamart/item/{sid}",
            "zepto":     f"https://www.zeptonow.com/pn/x/pvid/{sid}"}.get(p, "")

def esc(x): return html.escape(str(x if x is not None else "—"))

def load_idx(D):
    idx = {}
    for p in ("blinkit","instamart","zepto"):
        f = os.path.join(D, f"{p}_clean.json")
        if os.path.exists(f):
            for r in json.load(open(f)): idx[(p, str(r["source_id"]))] = r
    return idx

def app_col(p, sid, r):
    src = img_url(p, r.get("image_url"))
    imgtag = f'<img src="{esc(src)}" loading="lazy" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\'">' if src else ""
    noimg = f'<div class="noimg" style="display:{ "none" if src else "flex"}">no image</div>'
    url = link(p, sid)
    linktag = f'<a class="open" href="{esc(url)}" target="_blank" rel="noopener">🔗 open on {p}</a>' if url else ""
    return f'''<div class="app-col"><div class="app {p}">{p}</div>{imgtag}{noimg}
      <div class="pname">{esc(r.get("name",""))}</div>
      <div class="meta">⚖️ {esc(r.get("pack_text") or r.get("net_weight_g"))}</div>
      <div class="meta">💰 ₹{esc(r.get("price"))} &nbsp;·&nbsp; MRP ₹{esc(r.get("mrp"))}</div>
      {linktag}</div>'''

def match_card(grp, idx, flagged=False):
    recs = [(p, str(sid), idx.get((p, str(sid)), {})) for p, sid in grp]
    if flagged:
        apps = "".join(app_col(p, sid, r) for p, sid, r in recs)
        return f'''<div class="match flagged"><div class="apps">{apps}</div>
          <div class="reason warn"><b>⏸️ HELD — needs vision</b> — one app lists it twice → a HIDDEN
          difference (bottle/tetra/jar/promo). Not shown as a confirmed match until vision reads the pack.</div></div>'''
    brands = {str(r.get("brand","")).strip().lower() for _,_,r in recs if r.get("brand")}
    sizes  = {str(r.get("pack_text") or r.get("net_weight_g")) for _,_,r in recs}
    mrps   = [r.get("mrp") for _,_,r in recs if r.get("mrp")]
    bits = [f'same brand (<b>{esc(list(brands)[0]) if len(brands)==1 else "/".join(esc(b) for b in brands)}</b>)',
            f'same size (<b>{esc(list(sizes)[0]) if len(sizes)==1 else " / ".join(esc(s) for s in sizes)}</b>)']
    if len(set(mrps)) == 1 and len(mrps) >= 2: bits.append(f'same MRP (<b>₹{esc(mrps[0])}</b>)')
    elif mrps: bits.append(f'MRP ₹{esc(min(mrps))}–{esc(max(mrps))}')
    apps = "".join(app_col(p, sid, r) for p, sid, r in recs)
    return f'''<div class="match"><div class="apps">{apps}</div>
      <div class="reason"><b>✅ Same product</b> — {" · ".join(bits)}<br>
      <span class="how">🧠 2-pass AI judgment (Claude · prototype) · precision-first (uncertain held back)</span></div></div>'''

def unsure_card(m, idx):
    """A cross-app pair the RULE matched but HELD because prices disagree a lot — shown WITH THE REASON for verification."""
    mm = m.get("matches", {})
    recs = [(p, str(e.get("source_id")), idx.get((p, str(e.get("source_id"))), e)) for p, e in mm.items()]
    # per-app prices spelled out (the evidence behind the flag)
    pparts = [f'{p.capitalize()} ₹{e.get("price")}' for p, e in mm.items() if e.get("price")]
    prices = [e.get("price") for e in mm.values() if e.get("price")]
    gap = ""
    if len(prices) >= 2 and min(prices):
        gap = f" — a {round((max(prices) - min(prices)) / min(prices) * 100)}% gap (₹{min(prices)} vs ₹{max(prices)})"
    apps = "".join(app_col(p, sid, r) for p, sid, r in recs)
    return f'''<div class="match unsure"><div class="apps">{apps}</div>
      <div class="reason warn"><b>⚠️ UNSURE — held, not a confirmed match</b>
      <div class="ureason">📋 <b>Reason:</b> prices disagree across apps{gap}.</div>
      <div class="ureason">🏷️ <b>Prices seen:</b> {esc(" · ".join(pparts)) if pparts else "—"}</div>
      <div class="how">Why held: two listings of the SAME product usually price close. A gap this big can mean a
      different size/pack, a running promo, or a wrong match — so a human confirms it before we trust it.</div></div>'''

cards_by_sub = {}; flagged_by_sub = {}; unsure_by_sub = {}; total = 0; flagged_total = 0; unsure_total = 0
for sub in SUBS:
    D = SC.out_dir(sub)
    idx = load_idx(D)
    sg = os.path.join(D, "_shown_groups.json")
    if os.path.exists(sg):
        cards = [match_card(g, idx) for g in json.load(open(sg))]
        if cards: cards_by_sub[sub] = cards; total += len(cards)
    ff = os.path.join(D, "_flagged_twins.json")
    if os.path.exists(ff):
        fc = [match_card(g, idx, flagged=True) for g in json.load(open(ff))]
        if fc: flagged_by_sub[sub] = fc; flagged_total += len(fc)
    mp = os.path.join(D, "mapped.json")
    if os.path.exists(mp):
        us = [unsure_card(m, idx) for m in json.load(open(mp))
              if m.get("n_platforms", 0) >= 2 and "prices disagree" in (m.get("flag_reason") or "")]
        if us: unsure_by_sub[sub] = us; unsure_total += len(us)

nav = " ".join(f'<a href="#{s}">{s} ({len(cards_by_sub[s])})</a>' for s in cards_by_sub)
if unsure_by_sub: nav += f' <a href="#_unsure" style="color:#fb923c">⚠️ unsure ({unsure_total})</a>'
if flagged_by_sub: nav += f' <a href="#_flagged" style="color:#fbbf24">⏸️ held ({flagged_total})</a>'
body = ""
for sub, cards in cards_by_sub.items():
    body += f'<h2 id="{sub}">{sub} <span class="cnt">{len(cards)} matched products</span></h2>' + "".join(cards)
if unsure_by_sub:
    body += f'<h2 id="_unsure" style="color:#c2410c;border-color:#fb923c">⚠️ Unsure — price gap across apps ({unsure_total})</h2>'
    body += '<div style="margin:0 28px 10px;font-size:13px;color:#9a3412">These are paired by the rule but held back because prices differ a lot across apps — a human should confirm they\'re the same product before we trust them.</div>'
    for sub, us in unsure_by_sub.items():
        body += f'<h3 style="margin:12px 28px 4px;color:#9a3412;font-size:14px;text-transform:capitalize">{sub}</h3>' + "".join(us)
if flagged_by_sub:
    body += f'<h2 id="_flagged" style="color:#b45309;border-color:#f59e0b">⏸️ Held for Vision ({flagged_total})</h2>'
    for sub, fc in flagged_by_sub.items():
        body += f'<h3 style="margin:12px 28px 4px;color:#92400e;font-size:14px;text-transform:capitalize">{sub}</h3>' + "".join(fc)

OUTDIR = os.path.join(SC.ROOT, "garuda-intel", CATEGORY); os.makedirs(OUTDIR, exist_ok=True)
out = os.path.join(OUTDIR, "MATCHED_PRODUCTS.html")
open(out, "w").write(f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Garuda · Matched Products — {esc(CATEGORY)}</title>
<style>
 body{{font-family:system-ui,Arial;background:#f3f4f6;margin:0;color:#111;padding:0 0 60px}}
 header{{background:#0f172a;color:#fff;padding:22px 28px;position:sticky;top:0;z-index:5}}
 header h1{{margin:0 0 4px;font-size:20px}} header .sub{{color:#93c5fd;font-size:13px}}
 .stat{{display:inline-block;margin:8px 14px 0 0;font-size:13px}} .stat b{{color:#4ade80;font-size:16px}}
 nav{{padding:10px 28px;background:#1e293b;position:sticky;top:78px;z-index:4;overflow-x:auto;white-space:nowrap}}
 nav a{{color:#cbd5e1;font-size:12px;margin-right:12px;text-decoration:none}} nav a:hover{{color:#fff}}
 h2{{margin:26px 28px 10px;font-size:17px;text-transform:capitalize;border-bottom:2px solid #cbd5e1;padding-bottom:6px}}
 h2 .cnt{{font-size:12px;color:#64748b;font-weight:400}}
 .match{{background:#fff;border-radius:12px;margin:12px 28px;padding:14px;box-shadow:0 1px 3px #0002}}
 .match.flagged{{border:1px solid #f59e0b}}
 .match.unsure{{border:1px solid #fb923c}}
 .apps{{display:flex;gap:14px;flex-wrap:wrap}}
 .app-col{{flex:1;min-width:200px;border:1px solid #e5e7eb;border-radius:10px;padding:10px;background:#fafafa}}
 .app-col img{{width:100%;max-width:150px;height:140px;object-fit:contain;background:#fff;border-radius:8px;display:block;margin:0 auto 8px}}
 .noimg{{height:120px;align-items:center;justify-content:center;color:#bbb;font-size:12px;background:#fff;border-radius:8px;margin-bottom:8px}}
 .app{{display:inline-block;font-size:11px;font-weight:700;color:#fff;padding:2px 8px;border-radius:6px;margin-bottom:6px;text-transform:capitalize}}
 .blinkit{{background:#f8cd1c;color:#333}} .instamart{{background:#f60}} .zepto{{background:#4b1e9e}}
 .pname{{font-size:13px;font-weight:600;margin:2px 0 6px;min-height:34px}}
 .meta{{font-size:12px;color:#444;margin:2px 0}}
 .open{{display:inline-block;margin-top:6px;font-size:12px;color:#2563eb;text-decoration:none}} .open:hover{{text-decoration:underline}}
 .reason{{margin-top:10px;padding:9px 12px;background:#ecfdf5;border-left:4px solid #10b981;border-radius:6px;font-size:13px;color:#065f46}}
 .reason.warn{{background:#fffbeb;border-left-color:#f59e0b;color:#92400e}} .how{{color:#475569;font-size:12px}}
 .ureason{{font-size:13px;margin:4px 0;color:#7c2d12}}
</style></head><body>
<header><h1>🧾 Garuda — Every Matched Product · {esc(CATEGORY)}</h1>
 <div class="sub">Bangalore 560001 · matched across Blinkit / Instamart / Zepto · with reason + links</div>
 <div><span class="stat"><b>{total}</b> matched products</span>
      <span class="stat"><b>{unsure_total}</b> unsure (price gap)</span>
      <span class="stat"><b>{flagged_total}</b> held for vision</span>
      <span class="stat">precision-first · double-verified · 0 hardcodes</span></div></header>
<nav>{nav}</nav>
{body}</body></html>''')
print(f"[{CATEGORY}] saved {total} matched products ({unsure_total} unsure · {flagged_total} held) → {out}")

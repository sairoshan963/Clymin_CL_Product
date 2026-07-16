#!/usr/bin/env python3
"""
Garuda · Matched-products PAGE (visual proof of the matching agents).
Shows every AGENT-CERTIFIED cross-platform match in the cool-drinks category, with full
detail per platform: image · name · price · MRP · stock · link. Golden title + how it was
matched (strong-name vs price-confirmed). Open in any browser — images load live.

Run: python3 garuda/src/make_matches_page.py   Out: garuda-intel/MATCHED_PRODUCTS.html
"""
import os, csv, json, html
import subcategories as SC

ROOT = SC.ROOT
PLATS = ["blinkit", "instamart", "zepto"]

def img_url(platform, ref):
    if not ref: return ""
    ref = str(ref)
    if platform == "blinkit":   return ref if ref.startswith("http") else ""
    if platform == "instamart": return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""

def link_for(platform, sid):
    sid = str(sid)
    if platform == "blinkit":   return f"https://blinkit.com/prn/x/prid/{sid}"
    if platform == "instamart": return f"https://www.swiggy.com/instamart/item/{sid}"
    if platform == "zepto":     return f"https://www.zeptonow.com/pn/x/pvid/{sid}"
    return ""

def _db_matched():   # authoritative deduped-product count from the master DB (single source of truth)
    p = os.path.join(ROOT, "garuda-db", "data", "listings.csv")
    if not os.path.exists(p):
        return None
    m = {r["cly_id"] for r in csv.DictReader(open(p)) if r["status"] == "matched"}
    return len(m)
DB_MATCHED = _db_matched()

cards, n_total = [], 0
counts = {}
for sub in SC.CONFIG:
    OUT = SC.out_dir(sub)
    # certified masters from _shown_groups (the CURRENT certification) — was verified.csv, a dead pre-split
    # artifact that excluded newly-onboarded categories (e.g. oil-ghee) and left this page stale.
    sg = os.path.join(OUT, "_shown_groups.json"); mp = os.path.join(OUT, "mapped.json")
    if not (os.path.exists(sg) and os.path.exists(mp)): continue
    _mtmp = json.load(open(mp)); _l2m = {}
    for _m in _mtmp:
        for _p, _e in _m["matches"].items(): _l2m[(_p, str(_e["source_id"]))] = _m["master_id"]
        for _x in _m.get("extras", []): _l2m[(_x["platform"], str(_x["source_id"]))] = _m["master_id"]
    cert = set()
    for _g in json.load(open(sg)):
        for _p, _sid in _g:
            _mid = _l2m.get((_p, str(_sid)))
            if _mid: cert.add(_mid)
    if not cert: continue
    CLEAN = {}
    for p in PLATS:
        try:
            for r in json.load(open(os.path.join(OUT, f"{p}_clean.json"))):
                CLEAN[(p, str(r["source_id"]))] = r
        except FileNotFoundError: pass
    masters = {m["master_id"]: m for m in json.load(open(mp))}
    subn = 0
    for mid in cert:
        m = masters.get(mid)
        if not m: continue
        n_total += 1; subn += 1
        conf = m.get("confidence")
        how = "strong name match" if (conf or 0) >= 0.90 else "price-confirmed (same MRP)"
        tds = []
        for p in PLATS:
            e = m["matches"].get(p)
            if not e:
                tds.append('<td class="empty">— not on this app —</td>'); continue
            sid = str(e["source_id"]); rec = CLEAN.get((p, sid), {})
            iu = img_url(p, rec.get("image_url"))
            nm = html.escape(rec.get("name") or e.get("name") or "")
            price = e.get("price"); mrp = e.get("mrp")
            instock = e.get("in_stock")
            media = f'<img src="{html.escape(iu)}" onclick="lb(this.src)">' if iu else '<div class="noimg">no image</div>'
            pr = f'₹{price}' if price else '—'
            mrp_html = f'<span class="mrp">₹{mrp}</span>' if (mrp and price and mrp > price) else ''
            stock = '<span class="oos">OUT OF STOCK</span>' if instock is False else '<span class="ok">in stock</span>'
            link = link_for(p, sid)
            op = f'<a href="{html.escape(link)}" target="_blank">open ↗</a>' if link else ''
            tds.append(f'<td><div class="ph">{p.title()}</div>{media}<div class="nm">{nm}</div>'
                       f'<div class="pr">{pr} {mrp_html}</div>{stock}{op}</td>')
        cards.append(f'''<div class="card" data-sub="{sub}">
          <div class="head"><span class="prod">{html.escape(m.get("display_name") or "")}</span>
            <span class="sub">{sub}</span></div>
          <div class="meta">brand <b>{html.escape(m.get("brand") or "?")}</b> · size <b>{m.get("qty_ml_or_g","?")}ml ×{m.get("pack_count","?")}</b>
            · variant <b>{html.escape(m.get("variant") or "regular")}</b> · matched by <b>{how}</b></div>
          <table><tr>{"".join(tds)}</tr></table></div>''')
    counts[sub] = subn

opts = "".join(f'<option value="{s}">{s} ({counts[s]})</option>' for s in counts)
page = f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Garuda · Matched Products</title>
<style>
 body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f5f7;color:#12123a;margin:0}}
 header{{background:#12123a;color:#fff;padding:16px 22px;position:sticky;top:0;z-index:20}}
 header h1{{margin:0 0 4px;font-size:19px}} header p{{margin:0;opacity:.85;font-size:13px}}
 .bar{{background:#fff;padding:10px 22px;position:sticky;top:60px;z-index:19;box-shadow:0 1px 3px rgba(0,0,0,.1);font-size:14px}}
 select{{padding:6px 10px;border-radius:6px;border:1px solid #ccc;font-size:14px}}
 .wrap{{max-width:1080px;margin:0 auto;padding:16px}}
 .card{{background:#fff;border-radius:10px;margin:14px 0;padding:12px 14px;box-shadow:0 1px 4px rgba(0,0,0,.08)}}
 .head{{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}} .prod{{font-weight:700;font-size:15px}}
 .sub{{font-size:11px;color:#888}} .meta{{font-size:12px;color:#555;margin:6px 0 8px}}
 table{{width:100%;border-collapse:collapse;table-layout:fixed}}
 td{{width:33.3%;text-align:center;vertical-align:top;padding:8px;border-right:1px solid #f2f2f2}}
 td.empty{{color:#bbb;font-size:12px;padding-top:60px}}
 .ph{{font-size:11px;color:#666;font-weight:600;margin-bottom:6px}}
 img{{max-height:150px;max-width:100%;object-fit:contain;cursor:zoom-in;background:#fafafa;border-radius:6px}}
 .noimg{{color:#bbb;font-size:12px;padding:50px 0}}
 .nm{{font-size:12px;margin-top:6px;line-height:1.3;color:#333}}
 .pr{{font-weight:700;font-size:15px;margin-top:4px}} .mrp{{color:#999;text-decoration:line-through;font-weight:400;font-size:12px}}
 .ok{{color:#1a7d47;font-size:11px}} .oos{{color:#b32720;font-size:11px;font-weight:700}}
 a{{display:inline-block;margin-top:4px;font-size:11px;color:#2b6cb0}}
 #lb{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.9);z-index:100;justify-content:center;align-items:center}}
 #lb img{{max-height:90vh;max-width:92vw}} #lbc{{position:fixed;top:16px;right:24px;color:#fff;font-size:34px;cursor:pointer}}
</style></head><body>
<header><h1>🔗 Garuda · Matched Products — all categories</h1>
 <p><b>{DB_MATCHED} matched products</b> (deduped · master DB — the authoritative number) &nbsp;·&nbsp; {n_total} match cards below (incl. the same product on multiple shelves) · Blinkit / Instamart / Zepto · click any image to zoom</p></header>
<div class="bar">Show subcategory:
 <select onchange="filt(this.value)"><option value="all">all ({n_total})</option>{opts}</select></div>
<div class="wrap">{"".join(cards)}</div>
<div id="lb" onclick="this.style.display='none'"><span id="lbc">✕</span><img id="lbimg" src=""></div>
<script>
 function filt(v){{document.querySelectorAll('.card').forEach(c=>c.style.display=(v==='all'||c.dataset.sub===v)?'':'none');}}
 function lb(s){{document.getElementById('lbimg').src=s; document.getElementById('lb').style.display='flex';}}
</script></body></html>'''

path = os.path.join(ROOT, "garuda-intel", "MATCHED_PRODUCTS.html")
open(path, "w").write(page)
print(f"wrote {os.path.relpath(path, ROOT)}  ({n_total} matched products · full detail · zoomable images)")

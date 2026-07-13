#!/usr/bin/env python3
"""
Garuda · Human Verification Sheet builder.
Turns a subcategory's matches into a simple HTML page: each cross-platform match
shows the REAL product image + name + price from every platform, side by side,
so a human (Roshan) can eyeball "same product? yes/no" — the 3-question test
(brand / size / flavour). Certified rows are green; held-back rows are red with
the reason. Opens in any browser (uses live CDN image URLs from Akash's data).

Run:  GARUDA_SUBCAT=<sub> python3 garuda/src/make_verify_sheet.py
Out:  garuda-intel/<sub>/verify.html
"""
import json, os, csv, html
import subcategories as SC
import pstatus

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)

# --- rebuild full image URL per platform from the raw image ref ---
def img_url(platform, ref):
    if not ref:
        return None
    ref = str(ref)
    if platform == "blinkit":
        return ref if ref.startswith("http") else None
    if platform == "instamart":                       # Swiggy imageId
        return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if platform == "zepto":                            # Zepto CDN path
        return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return None

# source_id -> (name, image_url) per platform
lookup = {}
for plat in ("blinkit", "instamart", "zepto"):
    try:
        rows = json.load(open(os.path.join(OUT, f"{plat}_clean.json")))
    except FileNotFoundError:
        rows = []
    lookup[plat] = {str(r["source_id"]): r for r in rows}

# verdicts: which master_ids are certified, and reasons for held-back
certified = set()
reasons = {}
try:
    with open(os.path.join(OUT, "verified.csv")) as f:
        for r in csv.DictReader(f):
            certified.add(r["master_id"])
except FileNotFoundError:
    pass
try:
    with open(os.path.join(OUT, "needs_review.csv")) as f:
        for r in csv.DictReader(f):
            reasons[r["master_id"]] = r["reason"]
except FileNotFoundError:
    pass

masters = json.load(open(os.path.join(OUT, "mapped.json")))
cards = [m for m in masters if m["n_platforms"] >= 2]
# certified first, then held-back
cards.sort(key=lambda m: (m["master_id"] not in certified, m["master_id"]))

PLATS = [("blinkit", "Blinkit"), ("instamart", "Instamart"), ("zepto", "Zepto")]
PIDX = pstatus.platform_index(OUT)     # per-platform counts + brands, for empty-cell status

def prod_link(plat, sid):
    sid = str(sid)
    if plat == "blinkit":   return f"https://blinkit.com/prn/x/prid/{sid}"
    if plat == "instamart": return f"https://www.swiggy.com/instamart/item/{sid}"
    if plat == "zepto":     return f"https://www.zeptonow.com/pn/x/pvid/{sid}"
    return "#"

def cell(plat, m):
    e = m["matches"].get(plat)
    if not e:                                  # empty box -> labeled reason, not blank
        label = html.escape(str(pstatus.cell(plat, m, PIDX)))
        return f'<td class="miss"><div class="gap">{label}</div></td>'
    rec = lookup[plat].get(str(e["source_id"]), {})
    url = img_url(plat, rec.get("image_url"))
    img = f'<img loading="lazy" src="{html.escape(url)}">' if url else '<div class="noimg">no image</div>'
    link = html.escape(prod_link(plat, e["source_id"]))
    name = html.escape(e.get("name") or rec.get("name") or "")
    oos = "" if e.get("in_stock", True) else '<div class="oos">out of stock</div>'
    return (f'<td><a class="imgwrap" href="{link}" target="_blank" title="open product page">{img}</a>'
            f'<div class="nm">{name}</div>'
            f'<div class="pr">₹{e.get("price","")}</div>{oos}'
            f'<a class="lnk" href="{link}" target="_blank">open ↗</a></td>')

rows_html = []
for m in cards:
    mid = m["master_id"]
    ok = mid in certified
    badge = ('<span class="b ok">✅ Garuda says: SAME</span>' if ok
             else f'<span class="b no">🔒 Garuda HELD BACK</span><div class="rsn">{html.escape(reasons.get(mid,""))}</div>')
    tds = "".join(cell(p, m) for p, _ in PLATS)
    rows_html.append(f'''
    <div class="card {'okc' if ok else 'noc'}">
      <div class="head">
        <span class="mid">{mid}</span>
        <span class="ttl">{html.escape(m["display_name"])} · {m["qty_ml_or_g"]}ml ×{m["pack_count"]}</span>
        {badge}
        <span class="you">You: <label><input type="radio" name="{mid}"> 👍 agree</label>
                               <label><input type="radio" name="{mid}"> 👎 wrong</label></span>
      </div>
      <table><tr><th>Blinkit</th><th>Instamart</th><th>Zepto</th></tr><tr>{tds}</tr></table>
    </div>''')

n_ok = sum(1 for m in cards if m["master_id"] in certified)
n_held = len(cards) - n_ok
page = f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Garuda · verify {TARGET}</title>
<style>
 body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f5f7;margin:0;color:#1a1a2e}}
 header{{background:#12123a;color:#fff;padding:18px 22px;position:sticky;top:0;z-index:5}}
 header h1{{margin:0 0 4px;font-size:19px}} header p{{margin:0;opacity:.85;font-size:13px}}
 .tip{{background:#fff6d8;border-left:4px solid #f2c200;padding:10px 22px;font-size:13px}}
 .wrap{{padding:16px;max-width:1050px;margin:0 auto}}
 .card{{background:#fff;border-radius:10px;margin:14px 0;overflow:hidden;box-shadow:0 1px 4px rgba(0,0,0,.08);border-left:6px solid #ccc}}
 .okc{{border-left-color:#25a55f}} .noc{{border-left-color:#e0443e}}
 .head{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:10px 14px;border-bottom:1px solid #eee}}
 .mid{{font:12px monospace;color:#888}} .ttl{{font-weight:600;font-size:14px}}
 .b{{font-size:12px;font-weight:700;padding:3px 9px;border-radius:20px}}
 .b.ok{{background:#e3f6ec;color:#1a7d47}} .b.no{{background:#fde8e7;color:#b32720}}
 .rsn{{font-size:12px;color:#b32720;flex-basis:100%}}
 .you{{margin-left:auto;font-size:13px}} .you label{{margin-left:8px;cursor:pointer}}
 table{{width:100%;border-collapse:collapse;table-layout:fixed}}
 th{{font-size:12px;color:#666;padding:6px;background:#fafafa;border-bottom:1px solid #eee}}
 td{{width:33.3%;vertical-align:top;padding:12px;text-align:center;border-right:1px solid #f0f0f0}}
 .imgwrap{{height:150px;display:flex;align-items:center;justify-content:center}}
 img{{max-height:150px;max-width:100%;object-fit:contain}}
 .noimg{{color:#bbb;font-size:12px}} .miss{{vertical-align:middle}}
 .gap{{color:#a06010;background:#fff3e0;border:1px dashed #e0a050;border-radius:6px;padding:14px 8px;font-size:12px;font-weight:600}}
 .oos{{color:#b32720;font-size:11px;font-weight:700;margin-top:2px}}
 .nm{{font-size:12px;margin-top:6px;line-height:1.3}} .pr{{font-weight:700;margin-top:3px}}
 a.imgwrap{{cursor:zoom-in}} .lnk{{display:inline-block;margin-top:4px;font-size:11px;color:#2b6cb0;text-decoration:none}} .lnk:hover{{text-decoration:underline}}
</style></head><body>
<header>
 <h1>Garuda · Verify — {TARGET}</h1>
 <p>{len(cards)} cross-platform matches &nbsp;·&nbsp; ✅ {n_ok} certified &nbsp;·&nbsp; 🔒 {n_held} held back</p>
</header>
<div class="tip"><b>The test:</b> for each row look at the images → same <b>brand</b>? same <b>size</b>? same <b>flavour/type</b>? &nbsp;All yes → 👍 &nbsp; Any no → 👎 (tell Roshan the CLY id).</div>
<div class="wrap">{''.join(rows_html)}</div>
</body></html>'''

path = os.path.join(OUT, "verify.html")
open(path, "w").write(page)
print(f"{TARGET:<22} → {os.path.relpath(path, SC.ROOT)}  ({n_ok} certified, {n_held} held)")

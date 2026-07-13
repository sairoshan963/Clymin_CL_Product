#!/usr/bin/env python3
"""
UC2 · Cross-platform Price Parity — Yash-ready client view, ONE per category.
Header (what it is + who it's for) + table sorted WORST-FIRST with a per-row VERDICT.
SUSPECT big gaps (failed AI-verify) are HELD, not shown.
Run: NARADA_CATEGORY=cold-drinks-juices python3 uc_price_page.py
"""
import json, os, csv, html
import subcategories as SC

CATEGORY = os.environ.get("NARADA_CATEGORY", "cold-drinks-juices")
CATDIR = os.path.join(SC.ROOT, "narada-intel", CATEGORY)
f = os.path.join(CATDIR, "UC2_PRICE_PARITY.csv")
rows = list(csv.DictReader(open(f))) if os.path.exists(f) else []
vf = os.path.join(CATDIR, "_biggap_verdicts.json")
suspect = set(json.load(open(vf)).get("suspect", [])) if os.path.exists(vf) else set()

def esc(x): return html.escape(str(x if x not in (None,"") else "—"))
def is_suspect(r): return any(s.lower() in r["product"].lower() for s in suspect)

shown = [r for r in rows if not is_suspect(r)]          # already sorted worst-first by the CSV
held  = [r for r in rows if is_suspect(r)]
big = sum(1 for r in shown if r["verdict"]=="big gap")

VC = {"big gap":("#dc2626","🔴 big gap"),"gap":("#d97706","🟡 gap"),"consistent":("#059669","🟢 consistent")}
def pcell(r, app):
    v = r[app]
    if v == "": return '<td class="na">—</td>'
    return f'<td class="{ "cheap" if r["cheapest_app"]==app else "" }">₹{esc(v)}{" ✓" if r["cheapest_app"]==app else ""}</td>'
def row(r):
    col,label = VC.get(r["verdict"],("#555",r["verdict"]))
    promo = ' <span class="tag">verified promo</span>' if r["flag"]=="VERIFY" else ""
    return ("<tr>"
            f'<td class="pl">{esc(r["brand"])}</td><td class="pl">{esc(r["product"])}</td><td>{esc(r["pack_size"])}</td>'
            f'{pcell(r,"blinkit")}{pcell(r,"instamart")}{pcell(r,"zepto")}'
            f'<td class="cheap">{esc(r["cheapest_app"])}</td><td>+{esc(r["gap_pct"])}%</td>'
            f'<td style="color:{col};font-weight:700">{label}{promo}</td></tr>')

body = "".join(row(r) for r in shown)
heldH = "".join(f'<li>{esc(r["product"])} (+{esc(r["gap_pct"])}%) — sizes don\'t match, held for review</li>' for r in held) or "<li>none</li>"
d = shown[0] if shown else {"pincode":"—","city":"—","snapshot_date":"—"}

open(os.path.join(CATDIR, "UC2_PRICE_PARITY.html"), "w").write(f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>UC2 Price Parity — {esc(CATEGORY)}</title>
<style>
 body{{font-family:system-ui,Arial;background:#f3f4f6;margin:0;color:#111;padding:0 0 60px}}
 header{{background:#0f172a;color:#fff;padding:20px 26px}}
 header h1{{margin:0 0 6px;font-size:19px}} .meta{{font-size:12.5px;color:#cbd5e1;line-height:1.7}}
 .meta b{{color:#fff}} .stat{{display:inline-block;margin:8px 14px 0 0;font-size:13px}} .stat b{{color:#4ade80;font-size:16px}}
 .wrap{{overflow-x:auto;margin:16px 26px}}
 table{{border-collapse:collapse;background:#fff;width:100%;box-shadow:0 1px 3px #0002;border-radius:8px;overflow:hidden;font-size:12.5px}}
 th,td{{padding:8px 11px;text-align:center;border-bottom:1px solid #eee;white-space:nowrap}}
 th{{background:#1e293b;color:#fff;font-size:11px}}
 td.pl{{text-align:left;max-width:280px;white-space:normal}} td.pl:first-child{{text-transform:capitalize;color:#334155;font-weight:600}}
 td.cheap{{color:#059669;font-weight:700}} td.na{{color:#cbd5e1}}
 .tag{{background:#fee2e2;color:#991b1b;font-size:10px;padding:1px 6px;border-radius:8px;font-weight:600}}
 .held{{margin:6px 26px;font-size:12px;color:#92400e}}
</style></head><body>
<header>
 <h1>🔀 UC2 · Cross-platform Price Parity — {esc(CATEGORY)}</h1>
 <div class="meta">
   <b>What it tells you:</b> where the SAME product is priced DIFFERENTLY across Blinkit / Instamart / Zepto.<br>
   <b>Decision:</b> a rival (or you) is being undercut on one app → align price / match the promo.<br>
   <b>Target buyer:</b> Pricing / Revenue manager &nbsp;·&nbsp;
   <b>Location:</b> {esc(d.get("city"))} {esc(d.get("pincode"))} · {esc(d.get("snapshot_date"))} &nbsp;·&nbsp;
   certified matches only · big gaps AI-verified
 </div>
 <div><span class="stat"><b>{len(shown)}</b> products</span>
      <span class="stat"><b>{big}</b> big gaps (being undercut)</span>
      <span class="stat"><b>{len(held)}</b> held for review</span></div>
</header>
<div class="wrap"><table>
<tr><th>brand</th><th>product</th><th>pack</th><th>Blinkit</th><th>Instamart</th><th>Zepto</th><th>cheapest</th><th>gap</th><th>verdict</th></tr>
{body}</table></div>
<div class="held"><b>⚠️ Held for review (not shown as insight):</b><ul>{heldH}</ul></div>
</body></html>''')
print(f"[{CATEGORY}] UC2_PRICE_PARITY.html → {len(shown)} products · {big} big gaps · {len(held)} held")

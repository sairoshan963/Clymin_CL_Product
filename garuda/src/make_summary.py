#!/usr/bin/env python3
"""
Garuda · per-category SUMMARY sheet: total listings → distinct products → matched / single / held.
Saves SUMMARY.html in the category folder.
Run: GARUDA_CATEGORY=biscuits python3 make_summary.py   (default cold-drinks-juices)
"""
import json, os
import subcategories as SC

CATEGORY = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]

def n(path): return len(json.load(open(path))) if os.path.exists(path) else 0

rows = []
tot = {"bl":0,"in":0,"ze":0,"list":0,"prod":0,"matched":0,"held":0,"single":0}
for s in SUBS:
    D = SC.out_dir(s)
    mp = os.path.join(D, "mapped.json")
    if not os.path.exists(mp):
        rows.append({"sub":s,"bl":0,"in":0,"ze":0,"list":0,"prod":0,"matched":0,"held":0,"single":0}); continue
    bl = n(os.path.join(D,"blinkit_clean.json")); ins = n(os.path.join(D,"instamart_clean.json")); ze = n(os.path.join(D,"zepto_clean.json"))
    masters = json.load(open(mp))
    prod = len(masters)
    single = sum(1 for m in masters if m["n_platforms"] == 1)
    matched = n(os.path.join(D,"_shown_groups.json"))
    held = n(os.path.join(D,"_flagged_twins.json"))
    listings = bl+ins+ze
    rows.append({"sub":s,"bl":bl,"in":ins,"ze":ze,"list":listings,"prod":prod,"matched":matched,"held":held,"single":single})
    for k,v in (("bl",bl),("in",ins),("ze",ze),("list",listings),("prod",prod),("matched",matched),("held",held),("single",single)):
        tot[k]+=v

def tr(r, head=False):
    tag="th" if head else "td"
    cells=[r["sub"],r["bl"],r["in"],r["ze"],r["list"],r["prod"],r["matched"],r["held"],r["single"]]
    cls=' class="tot"' if r["sub"]=="TOTAL" else ""
    return f"<tr{cls}>"+"".join(f"<{tag}>{c}</{tag}>" for c in cells)+"</tr>"

head={"sub":"subcategory","bl":"Blinkit","in":"Instamart","ze":"Zepto","list":"total listings","prod":"distinct products","matched":"MATCHED (2+ apps)","held":"held (vision)","single":"single-app only"}
totrow={"sub":"TOTAL",**{k:tot[k] for k in ("bl","in","ze","list","prod","matched","held","single")}}

body = "<tr>"+"".join(f"<th>{head[k]}</th>" for k in ("sub","bl","in","ze","list","prod","matched","held","single"))+"</tr>"
body += "".join(tr(r) for r in rows) + tr(totrow)

OUTDIR = os.path.join(SC.ROOT,"garuda-intel",CATEGORY); os.makedirs(OUTDIR,exist_ok=True)
out = os.path.join(OUTDIR,"SUMMARY.html")
open(out,"w").write(f'''<!doctype html><html><head><meta charset="utf-8"><title>Garuda · Summary — {CATEGORY}</title>
<style>
 body{{font-family:system-ui,Arial;background:#f3f4f6;padding:24px;color:#111}}
 h1{{font-size:20px}} .sub{{color:#555;font-size:13px;margin-bottom:16px}}
 table{{border-collapse:collapse;background:#fff;box-shadow:0 1px 3px #0002;border-radius:8px;overflow:hidden;font-size:13px}}
 th,td{{padding:9px 12px;text-align:center;border-bottom:1px solid #eee}}
 th{{background:#0f172a;color:#fff;font-size:12px}}
 td:first-child,th:first-child{{text-align:left;text-transform:capitalize}}
 tr.tot td{{font-weight:700;background:#ecfdf5;border-top:2px solid #10b981}}
 .legend{{margin-top:14px;font-size:12px;color:#555;line-height:1.6;max-width:760px}}
</style></head><body>
<h1>🧾 Garuda — Summary · {CATEGORY}</h1>
<div class="sub">Bangalore 560001 · Blinkit / Instamart / Zepto</div>
<table>{body}</table>
<div class="legend">
 <b>total listings</b> = raw products scraped across the 3 apps.<br>
 <b>distinct products</b> = after de-duplicating within each app.<br>
 <b>MATCHED (2+ apps)</b> = same product confirmed on 2 or more apps (the shown matches).<br>
 <b>held (vision)</b> = flagged, hidden pack difference, awaiting vision — not shown.<br>
 <b>single-app only</b> = product exists on just ONE app → nothing to match it with (correctly not matched).
</div></body></html>''')
print(f"[{CATEGORY}]  listings {tot['list']}  ·  distinct {tot['prod']}  ·  matched {tot['matched']}  ·  held {tot['held']}  ·  single {tot['single']}  → {out}")

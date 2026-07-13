#!/usr/bin/env python3
"""
Narada · Category DASHBOARD table — one clear row per subcategory.
Listings · Products · Matched (2-app/3-app) · Held(unsure) · Platform-exclusive · Precision · Recall.
Open in any browser. Out: narada-intel/DASHBOARD.html
"""
import os, csv, json, html
import subcategories as SC

ROOT = SC.ROOT

def score(sub, certified):
    gt = os.path.join(ROOT, "narada", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    mp = os.path.join(SC.out_dir(sub), "mapped.json")
    if not (os.path.exists(gt) and os.path.exists(mp)): return (None, None)
    masters = json.load(open(mp)); cl = {}; pres = set()
    for m in masters:
        for p, e in m["matches"].items():
            pres.add((p, str(e["source_id"])))
            if m["master_id"] in certified: cl[(p, str(e["source_id"]))] = m["master_id"]
        for e in m.get("extras", []):
            pres.add((e["platform"], str(e["source_id"])))
            if m["master_id"] in certified: cl[(e["platform"], str(e["source_id"]))] = m["master_id"]
    TP = FP = FN = 0
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in pres or b not in pres: continue
        es = (a in cl and b in cl and cl[a] == cl[b])
        if pr["same"] and es: TP += 1
        elif pr["same"]: FN += 1
        elif es: FP += 1
    prec = round(TP / (TP + FP) * 100) if (TP + FP) else None
    rec = round(TP / (TP + FN) * 100) if (TP + FN) else None
    return (prec, rec)

rows = []
tot = {"list": 0, "prod": 0, "m2": 0, "m3": 0, "held": 0, "excl": 0}
for sub in SC.CONFIG:
    mp = os.path.join(SC.out_dir(sub), "mapped.json"); vp = os.path.join(SC.out_dir(sub), "verified.csv")
    if not os.path.exists(mp): continue
    cert = {r["master_id"] for r in csv.DictReader(open(vp))} if os.path.exists(vp) else set()
    masters = json.load(open(mp))
    d = {"list": 0, "prod": 0, "m2": 0, "m3": 0, "held": 0, "excl": 0}
    for m in masters:
        d["prod"] += 1; d["list"] += len(m["matches"]) + len(m.get("extras", []))
        if m["n_platforms"] >= 2:
            if m["master_id"] in cert: d["m2" if m["n_platforms"] == 2 else "m3"] += 1
            else: d["held"] += 1
        else: d["excl"] += 1
    prec, rec = score(sub, cert)
    for k in tot: tot[k] += d[k]
    rows.append((sub, d, prec, rec))

def cell(v, suf=""): return f"{v}{suf}" if v is not None else "—"
trs = []
for sub, d, prec, rec in rows:
    matched = d["m2"] + d["m3"]
    pflag = "" if prec is None else ("good" if prec >= 90 else "warn")
    trs.append(f'''<tr>
      <td class="sub">{sub}</td>
      <td>{d["list"]}</td><td>{d["prod"]}</td>
      <td class="m"><b>{matched}</b></td><td class="dim">{d["m2"]}</td><td class="dim">{d["m3"]}</td>
      <td class="held">{d["held"]}</td><td class="excl">{d["excl"]}</td>
      <td class="{pflag}">{cell(prec,"%")}</td><td class="{pflag}">{cell(rec,"%")}</td></tr>''')
tm = tot["m2"] + tot["m3"]
P, R = score("__all__", set())  # placeholder; compute overall below
# overall precision/recall = aggregate
TP = FP = FN = 0
for sub, d, prec, rec in rows:
    cert = {r["master_id"] for r in csv.DictReader(open(os.path.join(SC.out_dir(sub), "verified.csv")))} if os.path.exists(os.path.join(SC.out_dir(sub), "verified.csv")) else set()
    gt = os.path.join(ROOT, "narada", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    mp = os.path.join(SC.out_dir(sub), "mapped.json")
    if not os.path.exists(gt): continue
    masters = json.load(open(mp)); cl = {}; pres = set()
    for m in masters:
        for p, e in m["matches"].items():
            pres.add((p, str(e["source_id"])))
            if m["master_id"] in cert: cl[(p, str(e["source_id"]))] = m["master_id"]
        for e in m.get("extras", []):
            pres.add((e["platform"], str(e["source_id"])))
            if m["master_id"] in cert: cl[(e["platform"], str(e["source_id"]))] = m["master_id"]
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in pres or b not in pres: continue
        es = (a in cl and b in cl and cl[a] == cl[b])
        if pr["same"] and es: TP += 1
        elif pr["same"]: FN += 1
        elif not pr["same"] and es: FP += 1
oP = round(TP/(TP+FP)*100) if TP+FP else None
oR = round(TP/(TP+FN)*100) if TP+FN else None

total_tr = f'''<tr class="total">
  <td>TOTAL</td><td>{tot["list"]}</td><td>{tot["prod"]}</td>
  <td class="m"><b>{tm}</b></td><td class="dim">{tot["m2"]}</td><td class="dim">{tot["m3"]}</td>
  <td class="held">{tot["held"]}</td><td class="excl">{tot["excl"]}</td>
  <td>{cell(oP,"%")}</td><td>{cell(oR,"%")}</td></tr>'''

page = f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Narada · Category Dashboard</title>
<style>
 body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f5f7;color:#12123a;margin:0;padding:0 0 40px}}
 header{{background:#12123a;color:#fff;padding:18px 24px}} header h1{{margin:0 0 4px;font-size:20px}}
 header p{{margin:0;opacity:.85;font-size:13px}}
 .wrap{{max-width:1000px;margin:18px auto;padding:0 16px}}
 table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 6px rgba(0,0,0,.08);font-size:13px}}
 th,td{{padding:9px 8px;text-align:center;border-bottom:1px solid #f0f0f0}}
 th{{background:#eef0f6;font-size:11px;text-transform:uppercase;letter-spacing:.03em;color:#555}}
 td.sub{{text-align:left;font-weight:600}} td.m{{color:#1a7d47;font-size:15px}} td.dim{{color:#999;font-size:12px}}
 td.held{{color:#a06010}} td.excl{{color:#607d8b}} .good{{color:#1a7d47;font-weight:700}} .warn{{color:#c0392b;font-weight:700}}
 tr.total td{{background:#12123a;color:#fff;font-weight:700;border:0}}
 .legend{{font-size:12px;color:#555;margin:12px 4px;line-height:1.7}}
 .legend b{{color:#12123a}}
</style></head><body>
<header><h1>📊 Narada · Category Dashboard — Cool Drinks & Juices</h1>
 <p>one row per subcategory · agent-certified matches · honest measured accuracy</p></header>
<div class="wrap">
 <table>
  <tr><th>Subcategory</th><th>Listings</th><th>Products</th><th>Matched</th><th>2-app</th><th>3-app</th>
      <th>Held</th><th>Exclusive</th><th>Precision</th><th>Recall</th></tr>
  {''.join(trs)}
  {total_tr}
 </table>
 <div class="legend">
   <b>Listings</b> = raw items across the 3 apps &nbsp;·&nbsp; <b>Products</b> = distinct items after merging<br>
   <b>Matched</b> = same product linked on 2+ apps (shown) &nbsp;·&nbsp; <b>2-app / 3-app</b> = on how many apps<br>
   <b>Held</b> = unsure, kept for human review &nbsp;·&nbsp; <b>Exclusive</b> = on only 1 app (white-space)<br>
   <b>Precision</b> = of shown, % correct &nbsp;·&nbsp; <b>Recall</b> = of real matches, % found (measured vs gold set)
 </div>
</div></body></html>'''
open(os.path.join(ROOT, "narada-intel", "DASHBOARD.html"), "w").write(page)
print(f"wrote narada-intel/DASHBOARD.html  ({len(rows)} subcategories · overall {cell(oP,'%')}/{cell(oR,'%')})")

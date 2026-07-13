#!/usr/bin/env python3
"""
Narada · Gold-set checklist builder (accuracy measurement).
Generates a human-fillable SAME/DIFF checklist of candidate pairs per subcategory,
so Roshan builds the ground-truth answer key fast. Pulls a balanced sample:
  - LIKELY-SAME  : pairs Narada certified (tests PRECISION)
  - UNCERTAIN    : pairs Narada held for review (tests RECALL leakage)
  - CLEAR-DIFF   : same-size, different-brand pairs (easy DIFF labels, balance the set)
Then converts the filled checklist -> ground_truth_<sub>.json (accuracy_check reads it).

  make    : NARADA_SUBCAT=<sub> python3 build_goldset.py make    → _goldset/<sub>.csv (blank 'truth')
  convert : NARADA_SUBCAT=<sub> python3 build_goldset.py convert → ground_truth_<sub>.json
"""
import json, os, csv, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import subcategories as SC
import pstatus  # reuse image url logic? no — inline below

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)
GDIR = os.path.join(SC.ROOT, "narada-intel", "_goldset"); os.makedirs(GDIR, exist_ok=True)
CSVP = os.path.join(GDIR, f"{TARGET}.csv")
GTP = os.path.join(os.path.dirname(__file__), f"ground_truth_{TARGET.replace('-','_')}.json")
MODE = sys.argv[1] if len(sys.argv) > 1 else "make"

def img_url(p, ref):
    if not ref: return ""
    ref = str(ref)
    if p == "blinkit":   return ref if ref.startswith("http") else ""
    if p == "instamart": return "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""
def link(p, sid):
    sid = str(sid)
    return {"blinkit": f"https://blinkit.com/prn/x/prid/{sid}",
            "instamart": f"https://www.swiggy.com/instamart/item/{sid}",
            "zepto": f"https://www.zeptonow.com/pn/x/pvid/{sid}"}.get(p, "")

masters = json.load(open(os.path.join(OUT, "mapped.json")))
byid = {m["master_id"]: m for m in masters}
IMG = {}
for p in ("blinkit", "instamart", "zepto"):
    try:
        for r in json.load(open(os.path.join(OUT, f"{p}_clean.json"))):
            IMG[(p, str(r["source_id"]))] = (r.get("name") or "", img_url(p, r.get("image_url")))
    except FileNotFoundError:
        pass

def pair_of(m):
    ps = list(m["matches"].items())
    if len(ps) < 2: return None
    (pa, ea), (pb, eb) = ps[0], ps[1]
    return (pa, str(ea["source_id"]), ea.get("price")), (pb, str(eb["source_id"]), eb.get("price"))

if MODE == "make":
    cert = {r["master_id"] for r in csv.DictReader(open(os.path.join(OUT, "verified.csv")))} \
        if os.path.exists(os.path.join(OUT, "verified.csv")) else set()
    held = {r["master_id"] for r in csv.DictReader(open(os.path.join(OUT, "needs_review.csv")))} \
        if os.path.exists(os.path.join(OUT, "needs_review.csv")) else set()
    rows, seen = [], set()
    def add(m, tag, suggest):
        pr = pair_of(m)
        if not pr: return
        a, b = pr
        na, ia = IMG.get((a[0], a[1]), ("", "")); nb, ib = IMG.get((b[0], b[1]), ("", ""))
        rows.append([m["master_id"], tag, f"{m['qty_ml_or_g']}x{m['pack_count']}",
                     a[0], a[1], na[:40], a[2], b[0], b[1], nb[:40], b[2], suggest, "", ia, ib,
                     link(a[0], a[1]), link(b[0], b[1])])
    for mid in list(cert)[:14]:
        add(byid[mid], "LIKELY-SAME", "")
    for mid in list(held)[:8]:
        if byid.get(mid) and byid[mid]["n_platforms"] >= 2:
            add(byid[mid], "UNCERTAIN", "")
    # clear-diff: two different-brand masters of same size (definitely different)
    from collections import defaultdict
    bysize = defaultdict(list)
    for m in masters:
        if m["n_platforms"] >= 1 and m.get("brand"):
            bysize[(m["qty_ml_or_g"], m["pack_count"])].append(m)
    diffs = 0
    for key, ms in bysize.items():
        brs = {}
        for m in ms:
            brs.setdefault(m["brand"], m)
        if len(brs) >= 2 and diffs < 6:
            two = list(brs.values())[:2]
            a = two[0]["matches"]; b = two[1]["matches"]
            pa = list(a.items())[0]; pb = list(b.items())[0]
            na, ia = IMG.get((pa[0], str(pa[1]["source_id"])), ("", ""))
            nb, ib = IMG.get((pb[0], str(pb[1]["source_id"])), ("", ""))
            rows.append([f"DIFF-{diffs}", "CLEAR-DIFF", f"{key[0]}x{key[1]}",
                         pa[0], str(pa[1]["source_id"]), na[:40], pa[1].get("price"),
                         pb[0], str(pb[1]["source_id"]), nb[:40], pb[1].get("price"),
                         "DIFF", "", ia, ib, "", ""])
            diffs += 1
    with open(CSVP, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["master_id", "narada_tag", "size", "A_plat", "A_sid", "A_name", "A_price",
                    "B_plat", "B_sid", "B_name", "B_price", "suggest", "TRUTH(SAME/DIFF)",
                    "A_img", "B_img", "A_link", "B_link"])
        w.writerows(rows)
    print(f"{TARGET}: wrote {len(rows)} candidate pairs → {os.path.relpath(CSVP, SC.ROOT)}")
    print("  → fill the TRUTH(SAME/DIFF) column, then: python3 build_goldset.py convert")

elif MODE == "convert":
    pairs = []
    for r in csv.DictReader(open(CSVP)):
        t = r["TRUTH(SAME/DIFF)"].strip().upper()
        if t not in ("SAME", "DIFF"):
            continue
        pairs.append({"same": t == "SAME", "note": f"{r['narada_tag']} {r['A_name']} ~ {r['B_name']}",
                      "a": {"platform": r["A_plat"], "source_id": r["A_sid"]},
                      "b": {"platform": r["B_plat"], "source_id": r["B_sid"]}})
    json.dump({"subcategory": TARGET, "pincode": SC.PINCODE, "labeled_by": "human", "pairs": pairs},
              open(GTP, "w"), indent=2)
    print(f"{TARGET}: {len(pairs)} labeled pairs → {os.path.relpath(GTP, SC.ROOT)}")

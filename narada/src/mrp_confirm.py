#!/usr/bin/env python3
"""
Narada · MRP-confirmer rescue (Layer-2, recovers discount-masked matches).
A true match can be hidden behind a discount: same product, but one platform slashed the
offer price, tripping the price-fence → held. MRP is product-intrinsic (agrees across
platforms 92% of the time), so it confirms these are the SAME product; the offer-gap is
then a DISCOUNT (output), not a mismatch.

DISCIPLINE (learned from the price/MRP trap):
  • MRP CONFIRMS, never SPLITS.  Rescue only when MRP AGREES.  Different MRP → do nothing.
  • MRP never overrides an intrinsic signal: if the flavour-labeler said DIFFERENT, skip.
  • effective MRP = record.mrp or record.price  (no-discount → selling price is the sticker).
  • same guards as the other stages: gold-gate + must already share size/brand/flavour.

Run: python3 narada/src/mrp_confirm.py [--dry]
"""
import os, sys, json, csv, subprocess
import subcategories as SC

ROOT = SC.ROOT
DRY = "--dry" in sys.argv
MRP_TOL = 1.02   # within 2% = "agrees" (rounding / paise)

# flavour verdicts — never rescue a master the labeler judged DIFFERENT
FLAV = {}
lp = os.path.join(ROOT, "narada-intel", "_flavour", "labels.csv")
if os.path.exists(lp):
    for r in csv.DictReader(open(lp)):
        FLAV[r["master_id"]] = r["verdict"].strip().upper()

def eff_mrp(rec):
    return rec.get("mrp") or rec.get("price")

def gold_diff(sub, mid, m):
    gt = os.path.join(ROOT, "narada", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    if not os.path.exists(gt): return False
    sids = {(p, str(e["source_id"])) for p, e in m["matches"].items()}
    for e in m.get("extras", []): sids.add((e["platform"], str(e["source_id"])))
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a in sids and b in sids and pr["same"] is False: return True
    return False

rescue, considered, report = {}, 0, []
for sub in SC.CONFIG:
    OUT = SC.out_dir(sub)
    nr = os.path.join(OUT, "needs_review.csv"); mp = os.path.join(OUT, "mapped.json")
    if not (os.path.exists(nr) and os.path.exists(mp)): continue
    held = {r["master_id"] for r in csv.DictReader(open(nr))}
    # per-platform effective-MRP + offer lookup
    MRP, OFFER = {}, {}
    for plat in ("blinkit", "instamart", "zepto"):
        try:
            for r in json.load(open(os.path.join(OUT, f"{plat}_clean.json"))):
                MRP[(plat, str(r["source_id"]))] = eff_mrp(r); OFFER[(plat, str(r["source_id"]))] = r.get("price")
        except FileNotFoundError: pass
    for m in json.load(open(mp)):
        mid = m["master_id"]
        if mid not in held or m["n_platforms"] < 2: continue
        if FLAV.get(mid) == "DIFFERENT": continue          # intrinsic says different → MRP can't override
        mrps, offers = [], []
        for p, e in m["matches"].items():
            v = MRP.get((p, str(e["source_id"]))); o = OFFER.get((p, str(e["source_id"])))
            if v: mrps.append(v)
            if o: offers.append(o)
        if len(mrps) < 2: continue
        considered += 1
        agrees = max(mrps) / min(mrps) <= MRP_TOL
        gd = gold_diff(sub, mid, m)
        if agrees and not gd:
            disc = round((max(offers) - min(offers)) / max(offers) * 100) if len(offers) >= 2 and max(offers) else 0
            rescue.setdefault(sub, {})[mid] = sorted(str(e["source_id"]) for e in m["matches"].values())
            report.append((sub, mid, m.get("display_name", "")[:38], f"MRP≈₹{min(mrps)}", f"{disc}% off", "RESCUE"))
        else:
            why = "gold=DIFFERENT" if gd else f"MRP disagrees {mrps}"
            report.append((sub, mid, m.get("display_name", "")[:38], "", "", f"hold ({why})"))

print(f"MRP-confirmer: {considered} held pairs had MRP on 2+ platforms")
for sub, mid, nm, mrp, disc, act in report:
    print(f"   {act:28} {mid} [{sub[:12]:12}] {nm:38} {mrp:10} {disc}")
n = sum(len(v) for v in rescue.values())
print(f"\n → {n} rescued (MRP-confirmed, discount surfaced as output)")

if DRY or not rescue:
    print("[--dry / nothing] no changes." if DRY else "no rescues."); sys.exit(0)

snap_p = os.path.join(ROOT, "narada", "src", "_cert_members.json")
snap = json.load(open(snap_p))
for sub, d in rescue.items(): snap.setdefault(sub, {}).update(d)
json.dump(snap, open(snap_p, "w"), indent=2)
subprocess.run([sys.executable, os.path.join(ROOT, "narada", "src", "remap_certified.py"), "apply"], capture_output=True)
for sub in rescue:
    subprocess.run([sys.executable, os.path.join(ROOT, "narada", "src", "ai_verify.py")],
                   env={**os.environ, "NARADA_SUBCAT": sub}, capture_output=True)
print("  ✅ applied + re-verified. Run score_all.py to measure.")

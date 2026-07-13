#!/usr/bin/env python3
"""
Garuda · LESSONS regression suite — the machine catches its own mistakes.
Every hard-won lesson is encoded as an automated check. If a future change re-breaks
one, THIS fails loudly (exit 1) BEFORE a human ever sees bad output. This is the step
that lets Garuda review itself instead of depending on Roshan every time.

Asserts against the CURRENT built outputs + veda config (run the pipeline first).
Run: python3 garuda/tests/lessons_test.py
"""
import json, os, csv, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INTEL = os.path.join(ROOT, "garuda-intel")
VEDA = os.path.join(ROOT, "garuda-veda")
sys.path.insert(0, os.path.join(ROOT, "garuda", "src"))
import subcategories as SC
SUBS = list(SC.CONFIG)   # auto-tracks every configured subcategory (never goes stale)

checks = []
def check(name, ok, detail=""):
    ok = bool(ok)                 # coerce: some checks pass a list/int expr (e.g. `vanilla and choc`) → keep sum() valid
    checks.append(ok)
    mark = "✓" if ok else "✗"
    print(f"  {mark} {name}" + (f"  — {detail}" if detail and not ok else ""))

def jload(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default
def rows(sub, fn):
    p = os.path.join(SC.out_dir(sub), fn)     # resolve via out_dir → garuda-intel/<category>/<sub>/ (category-folder migration)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []
def mapped(sub):
    return jload(os.path.join(SC.out_dir(sub), "mapped.json"), [])

print("Garuda · LESSONS regression suite\n" + "="*52)

# ---- L1  brand normalization: glucon-d is ONE brand, not split ----
brands = jload(os.path.join(VEDA, "data", "brands.json"), {})
check("L1 glucon-d merged (no 'glucon d' split)",
      "glucon-d" in brands and "glucon d" not in brands,
      f"keys with glucon: {[b for b in brands if 'glucon' in b]}")

# ---- L2  manufacturer label: '7up' inferred, never 'pepsi imported' as a brand ----
bad_mfr = [b for b in brands if "imported" in b]
check("L2 manufacturer label blanked (no 'pepsi imported' brand)", not bad_mfr, f"{bad_mfr}")
check("L2 7up recognised as a brand", "7up" in brands)

# ---- L3  no blank platform cells in verified.csv (every gap labeled) ----
blanks = 0
for s in SUBS:
    for r in rows(s, "verified.csv"):
        for p in ("blinkit", "instamart", "zepto"):
            if r.get(p, "").strip() == "":
                blanks += 1
check("L3 no blank platform cells in verified.csv", blanks == 0, f"{blanks} blanks")

# ---- L4  verified.csv carries image + link evidence columns ----
# anchor on the FIRST subcat that has verified rows (soft-drinks can be empty in a given snapshot → brittle anchor)
r0 = next((rr for s in SUBS for rr in [rows(s, "verified.csv")] if rr), [])
cols = set(r0[0].keys()) if r0 else set()
need = {"blinkit_img", "instamart_img", "zepto_img", "blinkit_link", "instamart_link", "zepto_link"}
check("L4 verified.csv has image + link columns", need <= cols, f"missing {need - cols}")

# ---- L5  every subcategory has a veda knowledge file ----
missing_k = [s for s in SUBS if not os.path.exists(os.path.join(VEDA, "categories", SC.CONFIG[s]["category"], f"{s}.md"))]
check("L5 every subcategory has a veda knowledge file", not missing_k, f"missing {missing_k}")

# ---- L6  brand registry is cumulative (first_seen/last_seen present) ----
sample = next(iter(brands.values())) if brands else {}
check("L6 brand registry cumulative (first/last_seen)", "first_seen" in sample and "last_seen" in sample)

# ---- L7  all master ids are CLY####### ----
badids = []
for s in SUBS:
    for m in mapped(s):
        mid = str(m["master_id"])
        if not (mid.startswith("CLY") and mid[3:].isdigit()):
            badids.append(mid)
check("L7 all master ids CLY-format", not badids, f"{badids[:3]}")

# ---- L8  conservation: nothing invented (mapped ids ⊆ clean ids) ----
inv_total = 0
for s in SUBS:
    clean_ids = set()
    for p in ("blinkit", "instamart", "zepto"):
        for r in jload(os.path.join(SC.out_dir(s), f"{p}_clean.json"), []):
            clean_ids.add((p, str(r["source_id"])))
    for m in mapped(s):
        for p, e in m["matches"].items():
            if (p, str(e["source_id"])) not in clean_ids:
                inv_total += 1
check("L8 nothing invented (mapped ⊆ clean)", inv_total == 0, f"{inv_total} invented")

# ---- L9  confirmed-DIFFERENT precedents must NOT be certified ----
# (id, subcat, why) — these were reviewed and rejected; certifying them = regression
REJECTS = [
    ("soft-drinks", "CLY0000139", "Coke Zero vs Cherry Zero"),
    ("energy-drinks", "CLY0000425", "Monster Pipeline vs generic"),
    ("energy-drinks", "CLY0000428", "Monster regular vs Ultra"),
    ("energy-drinks", "CLY0000392", "Adrenaline Focus vs Performance"),
    ("fruit-juices", "CLY0000952", "Real Fruit Power vs Activ"),
    ("coconut-water", "CLY0001763", "Aloe Vera vs plain coconut"),
    ("soda-mixers", "CLY0001397", "Soda vs Tonic water"),
]
leaked = []
for s, mid, why in REJECTS:
    cert = {r["master_id"] for r in rows(s, "verified.csv")}
    if mid in cert:
        leaked.append(f"{mid} ({why})")
check("L9 rejected precedents stay held (not certified)", not leaked, f"LEAKED: {leaked}")

# ---- L10  price-fence: a certified OFFER gap >=1.35x is allowed ONLY if MRP confirms it
#          (same sticker price → it's a discount, not a mismatch). MRP confirms, never splits. D-038 ----
overgap = []
for s in SUBS:
    cert = {r["master_id"] for r in rows(s, "verified.csv")}
    for m in mapped(s):
        if m["master_id"] in cert:
            es = list(m["matches"].values())
            ps = [e["price"] for e in es if e.get("price")]
            emrp = [(e.get("mrp") or e.get("price")) for e in es if (e.get("mrp") or e.get("price"))]
            if len(ps) >= 2 and min(ps) > 0 and max(ps) / min(ps) >= 1.35:
                mrp_ok = len(emrp) >= 2 and min(emrp) > 0 and max(emrp) / min(emrp) <= 1.02
                if not mrp_ok:   # big offer gap AND MRP does NOT agree → genuinely implausible
                    overgap.append(f"{s}/{m['master_id']} {round(max(ps)/min(ps),2)}x")
check("L10 certified offer-gap >1.35x only when MRP confirms (discount)", not overgap, f"{overgap[:3]}")

# ---- L11  golden title: no platform clutter; Coca-Cola hyphen kept ----
clutter, hyphen_bad = [], []
for s in SUBS:
    for r in rows(s, "verified.csv"):
        dn = r.get("display_name", "")
        low = dn.lower()
        if "pet bottle" in low or "soft drink" in low:
            clutter.append(dn)
        if "coca cola" in low:   # should be "coca-cola"
            hyphen_bad.append(dn)
check("L11 golden titles stripped of clutter (no 'Pet Bottle'/'Soft Drink')", not clutter, f"{clutter[:2]}")
check("L11 Coca-Cola hyphen preserved", not hyphen_bad, f"{hyphen_bad[:2]}")

# ---- L12  flavour distinction working: vanilla vs chocolate are SEPARATE masters ----
cc = mapped("cold-coffee-iced-tea")
def variant_of(m): return m.get("variant", "")
vanilla = [m for m in cc if "vanilla" in variant_of(m)]
choc = [m for m in cc if "chocolate" in variant_of(m)]
mixed = [m for m in cc if "vanilla" in variant_of(m) and "chocolate" in variant_of(m)]
check("L12 flavour vocab distinguishes vanilla vs chocolate", vanilla and choc and not mixed,
      f"vanilla={len(vanilla)} choc={len(choc)} mixed={len(mixed)}")

# ---- L13  vocab has the coffee flavours + synonym map (Tata Coffee unlock) ----
vc = jload(os.path.join(VEDA, "data", "variant-config.json"), {})
flav = set(vc.get("flavours", []))
check("L13 coffee flavours in vocab", {"vanilla", "chocolate", "caramel", "hazelnut", "mocha"} <= flav)
check("L13 flavour synonym map present (lychee→litchi)", vc.get("flavour_synonyms", {}).get("lychee") == "litchi")

# ---- L14  certified volume sanity (catch a silent collapse) ----
total_cert = sum(len(rows(s, "verified.csv")) for s in SUBS)
check("L14 certified volume sane (>=190)", total_cert >= 190, f"only {total_cert}")

# ---- summary ----
passed = sum(checks)
print("="*52)
print(f"{passed}/{len(checks)} lesson-checks passed")
if passed != len(checks):
    print("❌ REGRESSION DETECTED — a learned lesson broke. Fix before shipping.")
    sys.exit(1)
print("✅ ALL LESSONS HOLD — safe to ship.")

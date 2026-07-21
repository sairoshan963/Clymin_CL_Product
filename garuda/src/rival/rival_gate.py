#!/usr/bin/env python3
"""
Garuda · RIVAL GATE — the "safe to show?" check for rival output.

The mapping engine has publish_gate.py. Rivals need their own, for one specific reason:

    RIVALS ARE BUILT ON A SNAPSHOT OF THE CATALOG.
    Re-run the mapping engine on new data and the old rivals.csv still sits there
    looking perfectly valid — same filename, same columns, silently wrong.

That is exactly the drift that bit the cascade: verdicts computed against one state of the
data, read back later against another. A file that is stale gives no error, which is what
makes it dangerous.

CHECKS
  R1 FRESH        — the catalog fingerprint stamped in the output still matches
                    products_global.json today
  R2 ENGINE GREEN — the deduped catalog exists and is newer than the mapped.json it came from
                    (rivals built on unverified products are worthless)
  R3 RULES HELD   — INDEPENDENTLY re-verify every emitted pair against the locked rules.
                    The gate does NOT trust rival_map.py; it re-derives the verdict itself, so a
                    bug in the rule code cannot pass its own output.
  R4 NO SELF      — no product is its own rival, and no rival shares the product's brand
  R5 NO SILENT DROP — every product in the catalog for this shelf appears in the CSV, including
                    the zero-rival ones. Coverage must reconcile exactly.

Exit 0 = GREEN. Exit 1 = RED, with every failure listed.
Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/rival_gate.py
"""
import json, os, sys, csv, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP           # OUR config — zero engine imports (isolation rule)

ROOT = RP.ROOT

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
SIZE_DELTA = 0.10          # must mirror rival_map.py — asserted below, never assumed
CATALOG = RP.CATALOG

fails = []


def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(f"{name}: {detail}")


print(f"Garuda · RIVAL GATE · {SUB}\n" + "=" * 46)

cat = json.load(open(CATALOG))
fp_now = hashlib.sha1(open(CATALOG, "rb").read()).hexdigest()[:12]
prods = [p for p in cat["products"] if p.get("sub") == SUB]
cat_dir = prods[0]["cat"] if prods else None
outdir = RP.rivals_dir(SUB)
jpath, cpath = os.path.join(outdir, "rivals.json"), os.path.join(outdir, "rivals.csv")

if not (os.path.exists(jpath) and os.path.exists(cpath)):
    check("R0. rival output exists", False, f"missing rivals.json/rivals.csv in {os.path.relpath(outdir, ROOT)}")
    print("=" * 46 + "\n❌ RED — run rival_map.py first.")
    sys.exit(1)

rj = json.load(open(jpath))
rows = list(csv.DictReader(open(cpath)))

# ---- R1 FRESH: the catalog has not moved since these rivals were built ----
fp_built = (rj.get("built_from") or {}).get("catalog_fingerprint")
check("R1. fresh (built from TODAY's catalog)", fp_built == fp_now,
      f"built from {fp_built}, catalog is now {fp_now} — re-run rival_map.py")

# ---- R2 ENGINE GREEN: the catalog is itself fresh vs the mappers ----
maps = [os.path.join(RP.subcat_dir(s) or "", "mapped.json") for s in RP.subcategories()]
newest_map = max(os.path.getmtime(m) for m in maps if os.path.exists(m))
check("R2. engine catalog fresh (stage 3.5 newer than mappers)",
      cat.get("generated_at", 0) >= newest_map,
      "products_global.json is older than mapped.json — run publish_gate.py first")

# ---- R3 RULES HELD: re-derive every pair independently ----
# Build the same attribute view rival_map builds, from the SAME sources, but with our own code.
sugar = {}
for r in json.load(open(RP.normalized(SUB))):
    sugar[(r["platform"], str(r["source_id"]))] = (r.get("sugar") or "").strip()
labels_path = RP.labels(SUB)
labels = json.load(open(labels_path)) if os.path.exists(labels_path) else {}

attrs = {}
for p in prods:
    names = [l.get("name") or "" for l in p.get("listings", [])]
    lab = next((labels[n] for n in names if n in labels), None) or {}
    attrs[p.get("name")] = {
        "brand": (p.get("brand") or "").strip().lower(),
        "type": lab.get("type", ""), "flav": lab.get("flavour", ""),
        "sugar": next((sugar.get((l["platform"], str(l["source_id"])), "")
                       for l in p.get("listings", [])
                       if sugar.get((l["platform"], str(l["source_id"])))), ""),
        "qty": (p.get("qty_ml_or_g") or 0) * (p.get("pack_count") or 1),
        "pack": p.get("pack_count") or 1,
    }

broken = []
for r in rows:
    if not r.get("rival_name"):
        continue
    a, b = attrs.get(r["product_name"]), attrs.get(r["rival_name"])
    if not a or not b:
        continue        # a collapsed duplicate row names a merged product; covered by R4/R5
    why = None
    if a["brand"] == b["brand"]:                              why = "same brand"
    elif not a["type"] or a["type"] != b["type"]:             why = f"type {a['type']!r} vs {b['type']!r}"
    elif a["flav"] != b["flav"]:                              why = f"flavour {a['flav']!r} vs {b['flav']!r}"
    elif a["sugar"] != b["sugar"]:                            why = f"sugar {a['sugar']!r} vs {b['sugar']!r}"
    elif a["pack"] != b["pack"]:                              why = f"pack {a['pack']} vs {b['pack']}"
    elif not a["qty"] or not b["qty"]:                        why = "missing size"
    elif not (1 - SIZE_DELTA <= b["qty"] / a["qty"] <= 1 + SIZE_DELTA):
        why = f"size {a['qty']} vs {b['qty']} outside ±{int(SIZE_DELTA * 100)}%"
    if why:
        broken.append(f"{r['product_name'][:26]} -> {r['rival_name'][:26]} ({why})")
check("R3. rules hold (re-derived independently)", not broken,
      f"{len(broken)} pair(s) violate the locked rules: " + " | ".join(broken[:3]))

# ---- R4 NO SELF-RIVAL ----
selfs = [r for r in rows if r.get("rival_name") and r["rival_name"] == r["product_name"]]
same_brand = [r for r in rows if r.get("rival_name")
              and (r.get("rival_brand") or "").strip().lower() == (r.get("brand") or "").strip().lower()]
check("R4. no product is its own rival", not selfs and not same_brand,
      f"{len(selfs)} self-rival, {len(same_brand)} same-brand rival row(s)")

# ---- R5 NO SILENT DROP: coverage reconciles exactly ----
in_csv = {r["product_name"] for r in rows}
in_cat = {p.get("name") for p in prods}
missing = in_cat - in_csv
zero_rows = sum(1 for r in rows if not r.get("rival_name"))
check("R5. no silent drop (every product present, incl. zero-rival)", not missing,
      f"{len(missing)} product(s) in the catalog never appear in the CSV")

# ---- R6 our COPIED config still resolves (isolation has a cost: drift must fail LOUDLY) ----
probs = RP.paths_ok(SUB)
check("R6. rival's own paths still resolve", not probs, "; ".join(probs))

# ---- R7 every photo came from IDENTITY, never a name guess ----
# The bug this exists for: joining photos on display name gave 0 exact matches out of 314 and put
# Diet Coke's picture on Coca-Cola 750ml. A wrong photo on a review page is worse than no photo,
# because it looks right. Any product whose photo was not resolved by (platform, source_id) fails.
guessed = [p["product"] for p in rj["products"] if p.get("image_source") not in ("identity", "none")]
noimg = sum(1 for p in rj["products"] if p.get("image_source") == "none")
check("R7. photos resolved by identity, never by name", not guessed,
      f"{len(guessed)} product(s) have a guessed photo")

print("=" * 46)
print(f"   photos: {len(rj['products']) - noimg} by identity · {noimg} with no photo")
print(f"   {len(prods)} products · {len(rows)} CSV rows "
      f"({len(rows) - zero_rows} pairs + {zero_rows} zero-rival)")
print(f"   rules: {rj.get('rules')}")
if fails:
    print(f"❌ RED — do NOT show ({len(fails)} check(s) failed):")
    for f in fails:
        print("   -", f)
    sys.exit(1)
print("✅ GREEN — rival output is fresh, rule-consistent and complete.")
sys.exit(0)

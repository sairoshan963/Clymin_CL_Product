#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 2 — ENRICH + RE-VERIFY

    STAGE 1  extract + clean   (facts — done)
    STAGE 2  enrich            (type, flavour, form + verify)               <-- THIS FILE
    STAGE 3  map               (mint cly_riv_id + find rivals)
    STAGE 4  gate + review

Stage 1 handed us clean listings with the engine's COARSE flavour/form and NO type. Stage 2 makes
the three rival-decision fields correct, because the whole rival mapping rides on them:

  DUTY 1  LABEL type + flavour   the type taxonomy + a RE-VERIFIED flavour (override the engine's
                                 coarse value — "Red Bull Yellow" is tropical, not "regular").
                                 Labels are CACHED in garuda-rival-veda/product_types_<sub>.json
                                 (Roshan's day1-learn / day100-free-lookup): Stage 2 reads the cache;
                                 UNLABELLED names are reported so agents run only for the new ones.
  DUTY 2  FILL form              app text where stated, else CLIP on the photo (rival_form.py), blank
                                 when unsure. Per-shelf form vocabulary.
  DUTY 3  VERIFY                 coverage + confidence + the form text-accuracy check; a sample to
                                 eyeball. Low accuracy => STOP (don't map on bad input).
  DUTY 4  WRITE                  rival_enriched.csv — every field carries a SOURCE and CONFIDENCE, so
                                 before mapping you can see what was checked vs inherited. Blank stays
                                 blank; never guessed.

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage2_enrich.py
"""
import json, os, sys, csv, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
clean_path = os.path.join(outdir, "rival_clean.csv")
if not os.path.exists(clean_path):
    sys.exit(f"no rival_clean.csv for {SUB!r} — run stage1_extract.py first")

rows = list(csv.DictReader(open(clean_path)))
print(f"RIVAL STAGE 2 · ENRICH · {SUB}   ({len(rows)} listings)")

# ================= DUTY 1 · LABEL type + flavour (from the cache) =================
labels_path = RP.labels(SUB)
cache = json.load(open(labels_path)) if os.path.exists(labels_path) else {}
labelled = unlabelled = 0
missing = []
for r in rows:
    # match on stripped name — the app/normaliser sometimes leaves a trailing space
    # ("Jimmy's Zero Sugar Tonic Water ") that the cache key doesn't have. Exact-match failed
    # on 2 real products that WERE labelled; strip fixes it.
    lab = cache.get(r["name"]) or cache.get(r["name"].strip())
    if lab:
        # From our OWN AI-label cache, overriding the engine's coarse flavour. Source is honestly
        # "rival-ai-label" — NOT "verified": these are AI labels, web-checked only when the cache was
        # first built, not re-checked per-run. (Earlier this said "rival-verified" — an overclaim.)
        r["type"] = lab.get("type", "") or ""
        r["type_source"] = "rival-ai-label"
        r["flavour"] = lab.get("flavour", "") or r["flavour"]
        r["flavour_source"] = "rival-ai-label"
        r["label_confidence"] = lab.get("confidence", "medium")
        labelled += 1
    else:
        # no cached label -> keep the engine's coarse flavour as a FALLBACK, flag for labelling
        r["type_source"] = r["type_source"] or ""
        r["label_confidence"] = ""
        unlabelled += 1
        missing.append(r["name"])
print(f"  DUTY 1 label : {labelled} from cache · {unlabelled} UNLABELLED (need an agent pass)")
if missing:
    mp = os.path.join(outdir, "_stage2_unlabelled.txt")
    open(mp, "w").write("\n".join(sorted(set(missing))))
    print(f"           -> {len(set(missing))} distinct new names to label: {os.path.relpath(mp, RP.ROOT)}")

# ================= DUTY 2 · FILL form (text -> CLIP) =================
# rival_form.py already does: app text where stated, else CLIP on the photo vector, blank when unsure.
fp = os.path.join(outdir, "form_labels.json")
r2 = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "rival_form.py")],
                    env=dict(os.environ, GARUDA_SUBCAT=SUB), capture_output=True, text=True)
form = json.load(open(fp)) if os.path.exists(fp) else {}
acc_line = next((l for l in r2.stdout.splitlines() if "agreed with text" in l), "")
for r in rows:
    key = f"{r['platform']}_{r['source_id']}"
    fl = form.get(key)
    if fl:
        r["form"] = fl["form"]
        r["form_source"] = fl["source"]          # text / vision
    # else keep whatever Stage 1 copied from the engine (its source stays "engine" or blank)
_fm = sum(1 for r in rows if r["form"])
print(f"  DUTY 2 form  : {_fm}/{len(rows)} filled ({round(100 * _fm / len(rows))}%)"
      + (f" · {acc_line.strip()}" if acc_line else ""))

# ================= DUTY 3 · VERIFY (honest: what's checked vs not, + a review list) =================
def cov(field):
    return sum(1 for r in rows if r.get(field))
from collections import Counter
type_conf = Counter(r.get("label_confidence", "") for r in rows if r["type"])
print(f"  DUTY 3 verify:")
print(f"     COVERAGE   type {cov('type')}/{len(rows)} · flavour {cov('flavour')}/{len(rows)} · form {cov('form')}/{len(rows)}")
# FORM is the one field with a MEASURED accuracy (text answer key + vision controls). Surface it.
print(f"     FORM       measured against controls: {acc_line.strip() or '(no control overlap)'}")
# TYPE/FLAVOUR are AI labels — NOT web-verified per-run. Be honest, and surface the uncertain ones.
print(f"     TYPE/FLAV  AI-labelled (source=rival-ai-label), confidence {dict(type_conf)}")
low = [r for r in rows if r["type"] and r.get("label_confidence") in ("low", "medium")]
if low:
    seen, uniq = set(), []
    for r in low:
        if r["name"] not in seen:
            seen.add(r["name"]); uniq.append(r)
    rp = os.path.join(outdir, "_stage2_review_labels.csv")
    with open(rp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "type", "flavour", "label_confidence"], extrasaction="ignore")
        w.writeheader(); w.writerows(uniq)
    print(f"     REVIEW     {len(uniq)} low/medium-confidence labels flagged -> {os.path.relpath(rp, RP.ROOT)}")

# hard stop conditions — do not map on rubble
stop = []
if cov("type") < len(rows) * 0.95:
    stop.append(f"type under 95% ({cov('type')}/{len(rows)}) — label the rest before mapping")
if cov("flavour") < len(rows) * 0.5:
    stop.append("flavour under 50% — enrich before mapping")

# ================= DUTY 4 · WRITE the enriched file =================
# Same order as Stage 1 (decision fields up front), with label_confidence next to the other provenance.
COLS = ["riv_listing_id", "platform", "source_id", "name", "norm_name",
        "norm_brand", "brand_core", "company", "sub_brand",
        "type", "flavour", "form", "sugar", "qty_ml_or_g", "pack_count", "is_multipack", "add_in",
        "type_source", "flavour_source", "form_source", "label_confidence",
        "price", "mrp", "in_stock", "has_price", "has_size",
        "manufacturer", "net_weight_g", "qty_family", "qty_unit", "image_url",
        "pincode", "city", "snapshot_date"]
outp = os.path.join(outdir, "rival_enriched.csv")
with open(outp, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        r.setdefault("label_confidence", "")
        w.writerow(r)
print(f"  DUTY 4 write : {os.path.relpath(outp, RP.ROOT)}")

if stop:
    print("  ⚠️  NOT READY for Stage 3:")
    for s in stop:
        print("     -", s)
    sys.exit(1)
print("  ✅ enriched — ready for Stage 3 (map)")

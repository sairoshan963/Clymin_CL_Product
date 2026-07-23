#!/usr/bin/env python3
"""
Garuda · RIVAL — FORM from the photo (can / bottle / tetra / pouch).

WHY
---
Roshan locked the format rule: can vs can, bottle vs bottle, single vs single, multi vs multi.
But `form` is 93% BLANK: only 29 of 397 soft-drink listings state it in the name or pack text, and
there is no more text to squeeze. A size convention would be worse than useless here — in India a
300ml Coca-Cola exists as BOTH a can and a PET bottle on the same shelf, so that rule would
confidently mislabel real products. Blank beats wrong.

The evidence that DOES exist is the picture. A can and a bottle are unmistakable in a photo.

HOW — no images are sent anywhere
---------------------------------
The engine already downloaded and encoded every photo at stage 2 into _embeddings.npz (512-dim CLIP
vectors keyed by platform_sourceid). CLIP puts images and text in the SAME space, so classifying is
just comparing vectors we already hold against a few text phrases. Free, offline, instant, and
identical on every run — where an API vision call would cost money, take minutes, and drift.

HONESTY RULES
  - a label is only kept when the winner beats the runner-up by MARGIN; otherwise BLANK
  - we MEASURE accuracy against the 29 listings whose form the TEXT already states, and print it.
    If the classifier disagrees with the text, the TEXT WINS — it is the app's own statement.
  - form is written to our own folder; the engine's normalized.json is never touched

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/rival_form.py
"""
import json, os, re, sys, csv
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP           # OUR config — zero engine imports

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
# MARGIN swept and MEASURED against the text-stated answer key (2026-07-21), not guessed:
#     0.03  -> coverage  57/397 (14%)   accuracy 10/10 (100%)
#     0.01  -> coverage 237/397 (60%)   accuracy 24/24 (100%)   <- chosen: last perfect point
#     0.005 -> coverage 315/397 (79%)   accuracy 26/28  (93%)   <- accuracy breaks here
#     0.001 -> coverage 382/397 (96%)   accuracy 26/28  (93%)
# Coverage past 0.01 is bought with wrong labels, and a wrong form creates a wrong RIVAL.
# CAVEAT kept in the open: the answer key is only 24 listings. 100% of 24 is encouraging, not proof.
MARGIN = float(os.environ.get("GARUDA_FORM_MARGIN", "0.01"))   # min gap between best and 2nd best
MODEL = os.environ.get("GARUDA_EMBED_MODEL", "clip-ViT-B-32")  # same model that made the vectors

# The forms that exist on THIS shelf, from our own config (garuda-rival-veda/forms_<sub>.json).
# WHY per-shelf: CLIP must pick one of the buckets offered — it has no "none of these" option. When
# soft-drinks were offered tetra and pouch, bundle/box photos were forced into them (a 300ml Sprite
# came back "tetra", Schweppes "pouch"). 77 such labels were produced and NOT ONE was validated,
# because the text answer key only ever states "can" or "bottle". Removing impossible buckets
# removes the wrong answer entirely — a shelf-scoped RULE in config, not a hardcode in code.
_FP = RP.forms(SUB)
if not os.path.exists(_FP):
    sys.exit(f"no form vocabulary for {SUB!r} — create {os.path.relpath(_FP, RP.ROOT)} first "
             f"(list only the container forms that genuinely exist on this shelf)")
PROMPTS = json.load(open(_FP))["forms"]

emb_path = os.path.join(RP.subcat_dir(SUB), "_embeddings.npz")
if not os.path.exists(emb_path):
    sys.exit(f"no embeddings at {emb_path} — run the engine's embed step for {SUB} first")
Z = np.load(emb_path, allow_pickle=True)

# what the TEXT already states — the answer key, always outranks the photo. SHELF-AWARE:
# match the shelf's OWN form names first, then a few SAFE synonyms. Fixed 2026-07-22 (ghee):
#   - "pet" is a MATERIAL (plastic), NOT a shape — a "PET Jar" is a jar, a "PET Bottle" is a bottle.
#     The shape word decides, not the material. (Old "pet -> bottle" mis-read every PET Jar as a bottle.)
#   - "tin" is a FORM on the ghee shelf (metal tin), but a synonym for "can" on the drinks shelf.
#     So "tin" resolves to whichever the shelf actually has. (Old "tin -> can" broke ghee tins.)
FORM_SYNONYMS = {"sachet": "pouch", "standee": "pouch", "pillow": "pouch", "carton": "tetra"}


def text_form(rec):
    """The app's own words → a form THIS shelf allows. Matches the shelf's own form names, then safe
    synonyms. Material words (PET) are ignored; the shape word wins."""
    blob = ((rec.get("name") or "") + " " + (rec.get("pack_text") or "")).lower()
    for form in PROMPTS:                                   # the shelf's OWN forms (jar/tin/pouch/...)
        if re.search(r"\b" + re.escape(form) + r"\b", blob):
            return form
    if "can" in PROMPTS and re.search(r"\btin\b", blob):   # drinks: a "tin" is a can (ghee has real tins)
        return "can"
    for syn, form in FORM_SYNONYMS.items():
        if form in PROMPTS and re.search(r"\b" + syn + r"\b", blob):
            return form
    return ""


rows = json.load(open(RP.normalized(SUB)))

from sentence_transformers import SentenceTransformer
model = SentenceTransformer(MODEL)
forms = list(PROMPTS)
flat = [p for f in forms for p in PROMPTS[f]]
owner = [f for f in forms for _ in PROMPTS[f]]
T = model.encode(flat, convert_to_numpy=True)
T = T / np.linalg.norm(T, axis=1, keepdims=True)

out, stats = {}, {"vision": 0, "text": 0, "blank_unsure": 0, "blank_novec": 0}
agree = disagree = 0
review = []

# CLIP trust is per-shelf: on form-critical shelves where forms look alike (ghee jar/tin/pouch, ~84%
# on CLIP), we SKIP CLIP entirely — text -> Claude vision -> blank — because the blind re-verify
# proved every CLIP mislabel was on ghee. On drinks (can/bottle obvious, 100%) CLIP stays on.
TRUST_CLIP = RP.trust_clip_form(SUB)

for r in rows:
    key = f"{r['platform']}_{r['source_id']}"
    tf = text_form(r)
    vec = Z[key] if key in Z.files else None

    vf, margin = "", 0.0
    if vec is not None and TRUST_CLIP:
        v = np.asarray(vec, dtype=np.float32)
        v = v / (np.linalg.norm(v) + 1e-9)
        sims = T @ v
        best = {}
        for f, s in zip(owner, sims):                 # best phrase per form
            best[f] = max(best.get(f, -1), float(s))
        rank = sorted(best.items(), key=lambda kv: -kv[1])
        margin = rank[0][1] - rank[1][1]
        if margin >= MARGIN:
            vf = rank[0][0]

    # TEXT WINS when it exists — it is the app's own statement, not our inference
    final, src = (tf, "text") if tf else ((vf, "vision") if vf else ("", ""))
    if tf and vf:
        agree += (tf == vf)
        disagree += (tf != vf)

    if src == "text":
        stats["text"] += 1
    elif src == "vision":
        stats["vision"] += 1
    elif vec is None:
        stats["blank_novec"] += 1
    else:
        stats["blank_unsure"] += 1

    if final:
        out[key] = {"form": final, "source": src, "margin": round(margin, 4)}
    review.append({"platform": r["platform"], "source_id": r["source_id"],
                   "name": (r.get("name") or "")[:70], "size": r.get("qty_ml_or_g"),
                   "text_form": tf, "vision_form": vf, "margin": round(margin, 4),
                   "final_form": final, "source": src})

outdir = RP.rivals_dir(SUB)

# --- CASCADE STEP 3: CLAUDE VISION on whatever text + CLIP could not resolve -------------------
# The form cascade is: (1) app text -> (2) CLIP zero-shot -> (3) Claude vision -> (4) blank.
# CLIP abstains on bundle/box/lifestyle shots; a real vision model reads them ("a box of 6 cans" ->
# can). Vision verdicts are CACHED in form_vision.json (built once per shelf by spawning vision
# agents over the blanks, with hidden text-form controls to MEASURE accuracy — soft-drinks: 15/15
# controls correct, 95/95 blanks resolved). Day-1 learn / day-100 free lookup, like the labels.
_vis_path = os.path.join(outdir, "form_vision.json")
_vis = json.load(open(_vis_path)) if os.path.exists(_vis_path) else {}
_n_vis = 0
for _k, _v in _vis.items():
    if _k not in out and _v.get("form"):        # only fill what text+CLIP left blank
        out[_k] = {"form": _v["form"], "source": _v.get("source", "claude-vision"), "margin": None}
        _n_vis += 1
if _n_vis:
    print(f"  CASCADE step 3 · Claude vision filled {_n_vis} blanks (cached in form_vision.json)")

# --- CASCADE STEP 0 (the FORM BRAIN — highest, except the app's own TEXT) ----------------------------
# The brain reasons with a per-shelf PRIOR + skepticism + the IMAGE and OVERRIDES CLIP/vision on the
# look-alike errors it was run over (a flat foil bag CLIP called 'can' -> pouch). It runs only on the
# DOUBTFUL subset, so CLIP still decides the confident majority for free (that IS the vote+verify).
# TEXT (the app's literal word) still wins — the brain never overrides a stated fact. (form_brain.py)
_brain_path = os.path.join(outdir, "form_brain.json")
_brain = json.load(open(_brain_path)) if os.path.exists(_brain_path) else {}
_n_brain = 0
for _k, _bf in _brain.items():
    _bf = _bf.get("form") if isinstance(_bf, dict) else _bf
    if not _bf:
        continue
    cur = out.get(_k)
    if cur and cur.get("source") == "text":       # app's own word beats our inference
        continue
    if not cur or cur.get("form") != _bf:
        _n_brain += 1
    out[_k] = {"form": _bf, "source": "brain", "margin": None}
if _n_brain:
    print(f"  CASCADE step 0 · FORM BRAIN set/corrected {_n_brain} forms (cached in form_brain.json)")

json.dump(out, open(os.path.join(outdir, "form_labels.json"), "w"), indent=1)
with open(os.path.join(outdir, "FORM_REVIEW.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(review[0].keys()))
    w.writeheader(); w.writerows(review)

n = len(rows)
filled = stats["text"] + stats["vision"]
print(f"FORM · {SUB}: {n} listings")
print(f"  from TEXT (app's own words) : {stats['text']}")
print(f"  from PHOTO (CLIP zero-shot) : {stats['vision']}")
print(f"  BLANK — too close to call   : {stats['blank_unsure']}")
print(f"  BLANK — no image vector     : {stats['blank_novec']}")
print(f"  coverage: {filled}/{n}  ({round(100 * filled / n)}%)   was {stats['text']} ({round(100 * stats['text'] / n)}%)")
print()
tot = agree + disagree
if tot:
    print(f"  ACCURACY CHECK vs the {tot} listings whose TEXT states the form:")
    print(f"     photo agreed with text : {agree}/{tot}  ({round(100 * agree / tot)}%)")
    print(f"     photo disagreed        : {disagree}   (text wins in every case)")
else:
    print("  no overlap to check accuracy against — do NOT trust these labels yet")
print(f"  → {os.path.relpath(os.path.join(outdir, 'FORM_REVIEW.csv'), RP.ROOT)}")

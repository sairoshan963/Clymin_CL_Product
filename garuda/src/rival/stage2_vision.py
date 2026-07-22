#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 2 helper — VISION FORM BUILD (repeatable)

The form cascade is text -> CLIP -> Claude vision -> blank. CLIP abstains on bundle/box/lifestyle
shots; a real vision model reads them. This script makes that vision step a REPEATABLE two-part flow
instead of a manual craft, so a new shelf (ghee, milk...) is turnkey:

    1. python3 stage2_vision.py prep     -> downloads the CLIP-blank photos + hidden text-form
                                            CONTROLS, writes batch files for the vision agents
    2. [spawn vision agents on the batch files, save each agent's JSON to vform/verdict_<n>.json]
    3. python3 stage2_vision.py ingest   -> scores the controls, and ONLY if accuracy passes,
                                            writes form_vision.json (the cache rival_form reads)

Why controls: the hidden controls are listings whose form the TEXT already states. The agents don't
know which are tests. If the vision verdicts disagree with the text on the controls, we do NOT trust
the batch — accuracy must clear the bar (default 90%) or ingest refuses. Measure, never assume.

Run:  GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage2_vision.py prep
      GARUDA_SUBCAT=soft-drinks python3 garuda/src/rival/stage2_vision.py ingest
"""
import json, os, sys, csv, urllib.request, hashlib
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
MIN_CONTROL_ACC = float(os.environ.get("GARUDA_VISION_MIN_ACC", "0.90"))
BATCH = 22
outdir = RP.rivals_dir(SUB)
# work dir for photos/manifests/verdicts — lives under the rival tree so it's inspectable + reusable
work = os.path.join(outdir, "_vision_work")
os.makedirs(work, exist_ok=True)


def thumb(u, w=400):
    if "media-assets.swiggy.com" in u and "/upload/" in u:
        return u.replace("/upload/", f"/upload/w_{w},h_{w},c_fit,q_auto,f_auto/", 1)
    if "cdn.zeptonow.com/production/" in u:
        return u.replace("/production/", f"/production/tr:w-{w},h-{w}/", 1)
    if "cdn.grofers.com/" in u:
        return u.replace("cdn.grofers.com/", f"cdn.grofers.com/cdn-cgi/image/width={w},quality=80/", 1)
    return u


def load_clean():
    return list(csv.DictReader(open(os.path.join(outdir, "rival_clean.csv"))))


def prep():
    # FORM_REVIEW.csv is written by rival_form BEFORE the vision step, so final_form empty = a CLIP blank.
    fr = os.path.join(outdir, "FORM_REVIEW.csv")
    if not os.path.exists(fr):
        sys.exit("run rival_form.py (or stage2_enrich.py) first to produce FORM_REVIEW.csv")
    review = list(csv.DictReader(open(fr)))
    clean = {(r["platform"], str(r["source_id"])): r for r in load_clean()}
    # already-resolved by a PRIOR vision run — don't re-classify these (saves agent work on re-runs)
    vpath = os.path.join(outdir, "form_vision.json")
    already = set(json.load(open(vpath))) if os.path.exists(vpath) else set()
    blanks, controls = [], []
    for rv in review:
        k = (rv["platform"], str(rv["source_id"]))
        img = clean.get(k, {}).get("image_url", "")
        if not img:
            continue
        if f"{k[0]}_{k[1]}" in already:          # a prior vision run already classified this listing
            continue
        if not rv["final_form"]:
            blanks.append((k, img, rv["name"]))
        elif rv["text_form"]:                      # text-known -> a hidden control (answer key)
            controls.append((k, img, rv["name"], rv["text_form"]))
    # deterministic control sample (no RNG — hash-ordered) so re-runs are stable
    controls.sort(key=lambda c: hashlib.sha1(f"{c[0]}".encode()).hexdigest())
    controls = controls[:15]

    manifest, jobs = [], []
    for i, (k, img, name) in enumerate(blanks):
        manifest.append({"id": f"B{i:03d}", "platform": k[0], "source_id": k[1], "name": name, "truth": ""})
        jobs.append((f"B{i:03d}", img, name))
    for i, (k, img, name, tf) in enumerate(controls):
        manifest.append({"id": f"C{i:03d}", "platform": k[0], "source_id": k[1], "name": name, "truth": tf})
        jobs.append((f"C{i:03d}", img, name))

    def dl(job):
        jid, url, name = job
        ext = ".png" if ".png" in url.lower() else ".jpg"
        p = os.path.join(work, jid + ext)
        try:
            req = urllib.request.Request(thumb(url), headers={"User-Agent": "Mozilla/5.0"})
            open(p, "wb").write(urllib.request.urlopen(req, timeout=25).read())
            return (jid, p)
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=12) as ex:
        files = dict(x for x in ex.map(dl, jobs) if x)
    manifest = [m for m in manifest if m["id"] in files]
    for m in manifest:
        m["file"] = files[m["id"]]
    json.dump(manifest, open(os.path.join(work, "manifest.json"), "w"), indent=1)

    # write batch files the vision agents read
    import glob
    for f in glob.glob(os.path.join(work, "batch*.txt")):
        os.remove(f)
    for bi in range(0, len(manifest), BATCH):
        lines = [f"{m['id']} | {m['file']}" for m in manifest[bi:bi + BATCH]]
        open(os.path.join(work, f"batch{bi // BATCH}.txt"), "w").write("\n".join(lines))
    nb = sum(1 for m in manifest if not m["truth"])
    nc = sum(1 for m in manifest if m["truth"])
    print(f"VISION PREP · {SUB}: {nb} blanks to classify + {nc} hidden controls, {(len(manifest)+BATCH-1)//BATCH} batches")
    print(f"  batches: {work}/batch*.txt")
    print(f"  NEXT: spawn a vision agent per batch (classify each image can/bottle/unsure),")
    print(f"        save each agent's JSON to {work}/verdict_<n>.json, then run: stage2_vision.py ingest")


def ingest():
    manp = os.path.join(work, "manifest.json")
    if not os.path.exists(manp):
        sys.exit("no manifest — run 'prep' first")
    man = {m["id"]: m for m in json.load(open(manp))}
    import glob
    verdicts = {}
    for vf in glob.glob(os.path.join(work, "verdict_*.json")):
        verdicts.update(json.load(open(vf)))
    if not verdicts:
        sys.exit(f"no verdicts — save the agents' JSON to {work}/verdict_<n>.json first")

    ok = bad = 0
    wrong = []
    for mid, m in man.items():
        if m["truth"] and mid in verdicts:
            if verdicts[mid] == m["truth"]:
                ok += 1
            else:
                bad += 1; wrong.append((m["name"], m["truth"], verdicts[mid]))
    tot = ok + bad
    acc = ok / tot if tot else 0
    print(f"VISION INGEST · {SUB}: control accuracy {ok}/{tot} ({round(100*acc)}%)   bar {int(MIN_CONTROL_ACC*100)}%")
    for n, t, v in wrong:
        print(f"   control WRONG: {n[:44]:46s} text={t} vision={v}")
    if tot and acc < MIN_CONTROL_ACC:
        sys.exit(f"REFUSED: control accuracy {round(100*acc)}% below bar {int(MIN_CONTROL_ACC*100)}% — do NOT trust these verdicts")

    # accept ONLY the forms that exist on THIS shelf (from forms_<sub>.json) — not a hardcoded list
    fp = RP.forms(SUB)
    shelf_forms = set(json.load(open(fp))["forms"]) if os.path.exists(fp) else set()
    cpath = os.path.join(outdir, "form_vision.json")
    cache = json.load(open(cpath)) if os.path.exists(cpath) else {}   # MERGE with any prior run
    added = 0
    for mid, m in man.items():
        if m["truth"]:
            continue
        v = verdicts.get(mid)
        if v in shelf_forms:
            k = f"{m['platform']}_{m['source_id']}"
            if k not in cache:
                added += 1
            cache[k] = {"form": v, "source": "claude-vision"}
    json.dump(cache, open(cpath, "w"), indent=1)
    print(f"  form_vision.json: +{added} new · {len(cache)} total vision-resolved forms (controls passed)")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "prep"
    (prep if mode == "prep" else ingest)()

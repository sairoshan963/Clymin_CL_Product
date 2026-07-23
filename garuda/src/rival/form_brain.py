#!/usr/bin/env python3
"""
Garuda · RIVAL · FORM BRAIN — the smart form decider (2026-07-23)

WHY: CLIP zero-shot mislabels look-alike packs (a flat foil bag tagged 'can'). The fix isn't "more CLIP"
or "blind rules" — it's an AI BRAIN that reasons with a per-shelf PRIOR + skepticism, verifies the
doubtful cases against the IMAGE, EXPLAINS every call, and leaves the truly-unclear BLANK. Proven on
chips (can 54 -> ~19 real; 45 flexible bags corrected, each with a reason).

FLOW (repeatable, mirrors stage2_vision):
    1. form_brain.py prep <sub> [all|rigid]  -> pick the DOUBTFUL listings (rigid over-claims + blanks,
                                                or ALL when the error is a common-form swap like milk),
                                                download photos, write batch files + the shelf's PRIOR context
    2. [spawn a FORM-BRAIN agent per batch -> save verdict_<n>.json = {id:{form,reason}}]
    3. form_brain.py ingest <sub>            -> write form_brain.json {platform_sourceid: form}, the
                                                HIGHEST-priority form source (rival_form reads it first)

Run:  GARUDA_SUBCAT=chips-wafers python3 garuda/src/rival/form_brain.py prep rigid
      GARUDA_SUBCAT=chips-wafers python3 garuda/src/rival/form_brain.py ingest
"""
import json, os, sys, csv, glob, urllib.request, collections
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "chips-wafers")
outdir = RP.rivals_dir(SUB)
work = os.path.join(outdir, "_formbrain")
os.makedirs(os.path.join(work, "img"), exist_ok=True)
RIGID = {"can", "tin", "box", "jar", "tetra", "bottle", "carton"}   # rigid/uncommon = the error-prone class
BATCH = 28


def thumb(u, w=400):
    if not u:
        return u
    if "media-assets.swiggy.com" in u and "/upload/" in u:
        return u.replace("/upload/", f"/upload/w_{w},h_{w},c_fit,q_auto,f_auto/", 1)
    if "cdn.zeptonow.com/production/" in u:
        return u.replace("/production/", f"/production/tr:w-{w},h-{w}/", 1)
    if "cdn.grofers.com/" in u:
        return u.replace("cdn.grofers.com/", f"cdn.grofers.com/cdn-cgi/image/width={w},quality=80/", 1)
    return u


def shelf_prior():
    """Per-shelf PRIOR: the valid forms (forms_<sub>.json) + measured base rates (current distribution)."""
    fp = RP.forms(SUB)
    forms = list(json.load(open(fp))["forms"]) if os.path.exists(fp) else []
    enr = os.path.join(outdir, "rival_enriched.csv")
    dist = collections.Counter()
    if os.path.exists(enr):
        dist = collections.Counter((r.get("form") or "").strip() for r in csv.DictReader(open(enr)) if (r.get("form") or "").strip())
    n = sum(dist.values()) or 1
    rates = ", ".join(f"{f} ~{round(100*dist.get(f,0)/n)}%" for f in sorted(forms, key=lambda f: -dist.get(f, 0)))
    dominant = dist.most_common(1)[0][0] if dist else (forms[0] if forms else "pouch")
    return forms, rates, dominant


def prep(mode):
    forms, rates, dominant = shelf_prior()
    enr = os.path.join(outdir, "rival_enriched.csv")
    rows = list(csv.DictReader(open(enr)))
    if mode == "all":
        doubt = rows
    elif mode == "minority":
        # verify only the MINORITY forms (<25% of the shelf) + blanks — the error-prone claims where
        # the dominant form(s) are already reliable. Efficient for already-decent shelves.
        fc = collections.Counter((r.get("form") or "").strip() for r in rows if (r.get("form") or "").strip())
        tot = sum(fc.values()) or 1
        minority = {f for f, c in fc.items() if c / tot < 0.25}
        doubt = [r for r in rows if (r.get("form") or "").strip() in minority or not (r.get("form") or "").strip()]
    else:  # rigid: the over-claim class + blanks (default)
        doubt = [r for r in rows if (r.get("form") or "").strip() in RIGID or not (r.get("form") or "").strip()]
    # dedupe by image (same product across apps) to save calls
    seen, jobs = set(), []
    for r in doubt:
        u = thumb(r.get("image_url"))
        if not u or u in seen:
            continue
        seen.add(u)
        jobs.append(r)

    def dl(i_r):
        i, r = i_r
        p = os.path.join(work, "img", f"{i:03d}.jpg")
        try:
            req = urllib.request.Request(thumb(r["image_url"]), headers={"User-Agent": "Mozilla/5.0"})
            open(p, "wb").write(urllib.request.urlopen(req, timeout=25).read())
            return {"id": f"{i:03d}", "file": p, "sid": f"{r['platform']}_{r['source_id']}",
                    "current": (r.get("form") or "blank"), "name": r["name"][:70], "url": thumb(r["image_url"])}
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=12) as ex:
        man = [m for m in ex.map(dl, list(enumerate(jobs))) if m]
    json.dump(man, open(os.path.join(work, "manifest.json"), "w"), indent=1)
    for f in glob.glob(os.path.join(work, "batch*.txt")) + glob.glob(os.path.join(work, "verdict_*.json")):
        os.remove(f)
    for bi in range(0, len(man), BATCH):
        lines = [f"{m['id']} | {m['file']} | current={m['current']} | {m['name']}" for m in man[bi:bi + BATCH]]
        open(os.path.join(work, f"batch{bi // BATCH}.txt"), "w").write("\n".join(lines))
    # the shelf PRIOR context the agents get (valid forms + base rates + the default)
    ctx = (f"SHELF: {SUB}\nVALID FORMS: {forms}\nBASE RATES (prior): {rates}\n"
           f"DEFAULT when unsure-but-flexible: {dominant}\n"
           f"SKEPTIC RULE: only assign a RIGID form (can/tin/box/jar/bottle/tetra) if the pack is CLEARLY rigid; "
           f"a flexible foil/plastic bag is a POUCH even if it looks boxy/tube-ish. Ignore the current= tag "
           f"(an unreliable tool set it, often WRONG) — judge the IMAGE. Genuinely can't tell -> 'unsure'.")
    open(os.path.join(work, "context.txt"), "w").write(ctx)
    print(f"FORM-BRAIN PREP · {SUB} [{mode}]: {len(doubt)} doubtful listings · {len(man)} unique images · "
          f"{(len(man)+BATCH-1)//BATCH} batches")
    print(f"  prior: {rates}")
    print(f"  batches + context.txt -> {work}")


def ingest():
    man = {m["id"]: m for m in json.load(open(os.path.join(work, "manifest.json")))}
    V = {}
    for vf in glob.glob(os.path.join(work, "verdict_*.json")):
        V.update(json.load(open(vf)))
    if not V:
        sys.exit(f"no verdicts — save the agents' JSON to {work}/verdict_<n>.json first")
    shelf_forms = set(json.load(open(RP.forms(SUB)))["forms"]) if os.path.exists(RP.forms(SUB)) else set()
    # dedup was by IMAGE, so one manifest entry stands for ALL listings sharing that photo — expand to them
    url2sids = collections.defaultdict(list)
    enr = os.path.join(outdir, "rival_enriched.csv")
    if os.path.exists(enr):
        for r in csv.DictReader(open(enr)):
            url2sids[thumb(r.get("image_url"))].append(f"{r['platform']}_{r['source_id']}")
    cache_path = os.path.join(outdir, "form_brain.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    added = 0
    for mid, m in man.items():
        v = V.get(mid)
        if not v:
            continue
        f = (v.get("form") if isinstance(v, dict) else v) or ""
        if f in shelf_forms:                      # unsure / off-vocab -> leave blank (held)
            for sid in (url2sids.get(m.get("url", "")) or [m["sid"]]):   # every sibling listing
                if cache.get(sid) != f:
                    added += 1
                cache[sid] = f
    json.dump(cache, open(cache_path, "w"), indent=1)
    print(f"FORM-BRAIN INGEST · {SUB}: +{added} · {len(cache)} total brain-decided forms -> form_brain.json")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "prep"
    if mode == "ingest":
        ingest()
    else:
        prep(sys.argv[2] if len(sys.argv) > 2 else "rigid")

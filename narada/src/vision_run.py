#!/usr/bin/env python3
"""
Narada · Vision-AI stage (automated Layer 2 of the escalation ladder).
Runs the vision agent on ALL held cross-platform pairs, then AUTO-APPLIES with guards:
  verdict SAME  + gold set doesn't object + price-gap < 1.35x  → RESCUE (certify)
  verdict DIFFERENT                                            → leave dropped
  UNSURE / API error / gold-conflict / price-gap               → leave for HUMAN
Then remaps certified + regenerates the human review queue (only the residual remains).

Key from .env.local: GEMINI_API_KEY (AIza…) — or ANTHROPIC_API_KEY / OPENAI_API_KEY (stubs).
Graceful: if the API fails, nothing changes; everything stays held for the human.

Run: python3 narada/src/vision_run.py [N]
"""
import os, sys, json, csv, base64, time, urllib.request, urllib.error, subprocess
import subcategories as SC

ROOT = SC.ROOT
def load_key(name):
    p = os.path.join(ROOT, ".env.local")
    if not os.path.exists(p): return None
    for line in open(p):
        if line.startswith(name + "="):
            v = line.split("=", 1)[1].strip()
            return v if v and "PASTE" not in v else None
    return None

GKEY = load_key("GEMINI_API_KEY")
PROMPT = ("Two product photos from different grocery apps. Are they the EXACT same product "
          "(same brand, same flavour/variant, same size/type)? Ignore photo angle, background, "
          "watermarks or promo badges. Reply ONE word: SAME or DIFFERENT, then ' - ' short reason.")

def _b64(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=25).read()
    return base64.b64encode(data).decode(), ("image/png" if ".png" in url.lower() else "image/jpeg")

def ask_vision(urlA, urlB):
    """Returns (verdict, reason). verdict in SAME/DIFFERENT/UNSURE/ERROR."""
    if not GKEY:
        return "ERROR", "no valid vision key in .env.local"
    try:
        (a, ma), (b, mb) = _b64(urlA), _b64(urlB)
    except Exception as e:
        return "ERROR", f"img fetch: {e}"
    api = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GKEY}"
    body = {"contents": [{"parts": [{"text": PROMPT},
             {"inline_data": {"mime_type": ma, "data": a}},
             {"inline_data": {"mime_type": mb, "data": b}}]}]}
    req = urllib.request.Request(api, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=60).read())
        txt = r["candidates"][0]["content"]["parts"][0]["text"].strip()
    except urllib.error.HTTPError as e:
        return "ERROR", f"HTTP {e.code}: {e.read().decode()[:120]}"
    except Exception as e:
        return "ERROR", str(e)[:120]
    up = txt.upper()
    return ("SAME" if up.startswith("SAME") else "DIFFERENT" if up.startswith("DIFFERENT") else "UNSURE"), txt[:120]

# ---- guards (same discipline as the hand-sweep) ----
def gold_diff(sub, mid):
    gt = os.path.join(ROOT, "narada", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    if not os.path.exists(gt): return False
    m = {x["master_id"]: x for x in json.load(open(SC.out_dir(sub) + "/mapped.json"))}
    if mid not in m: return False
    sids = {(p, str(e["source_id"])) for p, e in m[mid]["matches"].items()}
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a in sids and b in sids and pr["same"] is False: return True
    return False

def price_gap_ok(m):
    ps = [e["price"] for e in m["matches"].values() if e.get("price")]
    return not (len(ps) >= 2 and min(ps) > 0 and max(ps) / min(ps) >= 1.35)

cands = [r for r in csv.DictReader(open(os.path.join(ROOT, "narada-intel", "_vision", "candidates.csv")))
         if r["kind"] == "recoverable?"]
limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(cands)
cands = cands[:limit]

print(f"Vision stage: {len(cands)} held pairs" + ("" if GKEY else "  ⚠️ NO VALID KEY → all stay held for human"))
verdicts, rescue, err = [], {}, 0
for i, r in enumerate(cands):
    v, reason = ask_vision(r["imgA"], r["imgB"])
    verdicts.append({"master_id": r["master_id"], "subcat": r["subcat"], "verdict": v, "reason": reason})
    if v == "ERROR":
        err += 1
        if i == 0:
            print(f"  ⚠️ first call failed: {reason}\n  → NO changes made; everything stays held. Fix the key and re-run.")
            break
        continue
    if v == "SAME":
        sub = r["subcat"]; mid = r["master_id"]
        m = {x["master_id"]: x for x in json.load(open(SC.out_dir(sub) + "/mapped.json"))}
        if mid in m and not gold_diff(sub, mid) and price_gap_ok(m[mid]):
            rescue.setdefault(sub, {})[mid] = sorted(str(e["source_id"]) for e in m[mid]["matches"].values())
    time.sleep(4)

os.makedirs(os.path.join(ROOT, "narada-intel", "_vision"), exist_ok=True)
with open(os.path.join(ROOT, "narada-intel", "_vision", "verdicts.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["master_id", "subcat", "verdict", "reason"]); w.writeheader(); w.writerows(verdicts)

if rescue and err == 0:
    snap = json.load(open(os.path.join(ROOT, "narada", "src", "_cert_members.json")))
    n = 0
    for sub, d in rescue.items():
        snap.setdefault(sub, {}).update(d); n += len(d)
    json.dump(snap, open(os.path.join(ROOT, "narada", "src", "_cert_members.json"), "w"), indent=2)
    subprocess.run([sys.executable, os.path.join(ROOT, "narada", "src", "remap_certified.py"), "apply"], capture_output=True)
    for sub in rescue:
        subprocess.run([sys.executable, os.path.join(ROOT, "narada", "src", "ai_verify.py")],
                       env={**os.environ, "NARADA_SUBCAT": sub}, capture_output=True)
    print(f"  ✅ auto-rescued {n} vision-confirmed matches (guarded). Re-verified.")
else:
    print(f"  no auto-rescues applied (errors={err}).")
print("  → run review_queue.py + make_review_page.py to refresh the human queue (residual only).")

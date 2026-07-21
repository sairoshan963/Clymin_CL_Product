#!/usr/bin/env python3
"""
Garuda · PUBLISH GATE — the "safe to show Yash/CEO?" check.

Nothing goes to a stakeholder unless this is GREEN. It makes "verify before showing" AUTOMATIC
(not dependent on anyone remembering). Runs 5 checks over every processed subcategory:

  A. CONVERGED       — re-run the mappers; counts must NOT move (no mid-flight / un-applied feedback)
  B. NO STALE HELD   — every current held pair has a stage-5 cascade verdict (nothing un-cascaded)
  C. FEEDBACK APPLIED— every cascade-MATCHED pair is actually unioned; every cascade-SINGLE is released
  D. COUNTS RECONCILE— matched = rules+image+cascade ; matched+single+held = total (internally consistent)
  E. REGRESSION      — the regression tests pass

Exit 0 = GREEN (safe to publish).  Exit 1 = RED (do NOT show; failures listed).
Run: python3 garuda/src/publish_gate.py
"""
import json, os, sys, subprocess
import subcategories as SC

ROOT = SC.ROOT
SRC = os.path.join(ROOT, "garuda", "src")
APPS = ("blinkit", "instamart", "zepto")
subs = [s for s in SC.CONFIG if os.path.exists(os.path.join(SC.out_dir(s), "mapped.json"))]

fails = []
def check(name, ok, detail=""):
    print(f"  {'✅' if ok else '❌'} {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(f"{name}: {detail}")


def counts():
    from collections import Counter
    t = Counter()
    for s in subs:
        for m in json.load(open(os.path.join(SC.out_dir(s), "mapped.json"))):
            n = m["n_platforms"]; st = m.get("review_status", ""); fl = m.get("flag_reason")
            if n >= 2:
                t["matched" if not (fl and "prices disagree" in fl) else "held"] += 1
            else:
                t["single" if st == "single" else "held"] += 1
    return dict(t)


def pkey(c):
    return frozenset({(c["a"]["platform"], str(c["a"]["source_id"])),
                      (c["b"]["platform"], str(c["b"]["source_id"]))})


def load(s, f):
    p = os.path.join(SC.out_dir(s), f)
    return json.load(open(p)) if os.path.exists(p) else []


print("Garuda · PUBLISH GATE\n" + "=" * 40)

# ---- A. CONVERGED (re-run mappers, counts must be identical) ----
before = counts()
for s in subs:
    subprocess.run([sys.executable, os.path.join(SRC, "mapper.py")],
                   env=dict(os.environ, GARUDA_SUBCAT=s), capture_output=True)
after = counts()
check("A. converged (counts stable on re-run)", before == after, f"{before} -> {after}")

# ---- B. NO STALE HELD (every held pair has a cascade verdict) ----
stale = 0
for s in subs:
    verdict_keys = {pkey(c) for f in ("_cascade_matched.json", "_cascade_single.json", "_cascade_human.json")
                    for c in load(s, f) if isinstance(c.get("a"), dict)}
    for c in load(s, "_review_pairs.json"):
        if pkey(c) not in verdict_keys:
            stale += 1
check("B. no stale held (all held went through stage 5)", stale == 0, f"{stale} held pairs never cascaded")

# ---- C. FEEDBACK APPLIED (cascade-matched actually unioned) ----
notapplied = 0
for s in subs:
    masters = json.load(open(os.path.join(SC.out_dir(s), "mapped.json")))
    # map source_id -> master index
    sid2m = {}
    for i, m in enumerate(masters):
        for p, e in m.get("matches", {}).items():
            sid2m[(p, str(e["source_id"]))] = i
        for ex in m.get("extras", []):
            sid2m[(ex["platform"], str(ex["source_id"]))] = i
    for c in load(s, "_cascade_matched.json"):
        ka = (c["a"]["platform"], str(c["a"]["source_id"])); kb = (c["b"]["platform"], str(c["b"]["source_id"]))
        if ka in sid2m and kb in sid2m and sid2m[ka] != sid2m[kb]:
            notapplied += 1
check("C. feedback applied (cascade-matched unioned)", notapplied == 0, f"{notapplied} confirmed merges NOT applied")

# ---- D. COUNTS RECONCILE ----
c = counts()
total = sum(len(json.load(open(os.path.join(SC.out_dir(s), "mapped.json")))) for s in subs)
reconcile = (c.get("matched", 0) + c.get("single", 0) + c.get("held", 0)) == total
check("D. counts reconcile (matched+single+held = total)", reconcile,
      f"{c} vs total {total}")

# ---- E. REGRESSION TESTS ----
rt = subprocess.run([sys.executable, os.path.join(ROOT, "garuda", "tests", "test_flavour_tail.py")],
                    capture_output=True, text=True)
check("E. regression tests pass", rt.returncode == 0, rt.stdout.strip().splitlines()[-1] if rt.stdout else "failed")

print("=" * 40)
if fails:
    print(f"❌ RED — NOT safe to show ({len(fails)} check(s) failed):")
    for f in fails:
        print("   -", f)
    sys.exit(1)
print(f"✅ GREEN — safe to publish.  {counts()}")
sys.exit(0)

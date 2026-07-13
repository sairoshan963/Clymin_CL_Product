#!/usr/bin/env python3
"""
Narada · Reconciler (guard) — DETECT & REPORT ONLY, never fixes.
Audits the whole chain: raw clean -> normalized -> mapped, so nothing is
silently lost or invented. Writes reconciliation_report.md with a PASS/FAIL.
"""
import json, os

import subcategories as SC
ROOT = SC.ROOT
TARGET, _C = SC.cfg()
OUT_DIR = SC.out_dir(TARGET)

clean = {}
clean_ids = {}
for p in ("blinkit", "instamart", "zepto"):
    data = json.load(open(os.path.join(OUT_DIR, f"{p}_clean.json")))
    clean[p] = len(data)
    clean_ids[p] = {str(r["source_id"]) for r in data}

norm = json.load(open(os.path.join(OUT_DIR, "normalized.json")))
norm_by_plat = {}
norm_ids = {}
for r in norm:
    norm_by_plat[r["platform"]] = norm_by_plat.get(r["platform"], 0) + 1
    norm_ids.setdefault(r["platform"], set()).add(str(r["source_id"]))

masters = json.load(open(os.path.join(OUT_DIR, "mapped.json")))
mapped_ids = {}
for m in masters:
    for plat, entry in m["matches"].items():
        mapped_ids.setdefault(plat, set()).add(str(entry["source_id"]))
    for ex in m.get("extras", []):           # count kept same-platform extras too
        mapped_ids.setdefault(ex["platform"], set()).add(str(ex["source_id"]))

lines = []
def out(s=""): lines.append(s); print(s)

verdict_fail = []
out("# Narada · Reconciliation Report — soft-drinks")
out()
out("## Count flow per platform")
out("| platform | clean | normalized | represented in mapped |")
out("|---|---|---|---|")
for p in ("blinkit","instamart","zepto"):
    c, n, mp = clean[p], norm_by_plat.get(p,0), len(mapped_ids.get(p,set()))
    out(f"| {p} | {c} | {n} | {mp} |")
    if n != c:
        verdict_fail.append(f"{p}: clean({c}) != normalized({n})")

out()
out("## Conservation check (nothing lost/invented)")
# 1. every mapped source_id must exist in the clean data (no invention)
invented = []
for p, ids in mapped_ids.items():
    missing = ids - clean_ids.get(p, set())
    if missing:
        invented.append((p, list(missing)[:5]))
if invented:
    verdict_fail.append(f"INVENTED ids not in clean data: {invented}")
    out(f"- ❌ invented products found: {invented}")
else:
    out(f"- ✅ every mapped product traces back to a clean source_id (no invention)")

# 2. items dropped between normalized and mapped (same-platform collisions in a component)
dropped = {}
for p in ("blinkit","instamart","zepto"):
    d = norm_ids.get(p,set()) - mapped_ids.get(p,set())
    if d:
        dropped[p] = len(d)
total_norm = len(norm)
total_mapped_ids = sum(len(v) for v in mapped_ids.values())
out(f"- normalized items: {total_norm}  |  represented in mapped: {total_mapped_ids}")
if dropped:
    out(f"- ⚠️ items in normalized but NOT represented in mapped (per platform): {dropped}")
    out(f"    (cause: when a component merged 2 items from the SAME platform, mapper kept only the cheaper.)")
    if sum(dropped.values()) > 0:
        verdict_fail.append(f"{sum(dropped.values())} normalized items not represented in mapped output")
else:
    out(f"- ✅ all normalized items represented in mapped output")

out()
out("## VERDICT")
if verdict_fail:
    out(f"### ⚠️ ATTENTION — {len(verdict_fail)} issue(s):")
    for v in verdict_fail: out(f"- {v}")
    out("\n(Guard reports only — escalate to Roshan; do not auto-fix.)")
else:
    out("### ✅ PASS — nothing lost, nothing invented.")

open(os.path.join(OUT_DIR, "reconciliation_report.md"), "w").write("\n".join(lines))
print(f"\nwrote: narada-intel/soft-drinks/reconciliation_report.md")

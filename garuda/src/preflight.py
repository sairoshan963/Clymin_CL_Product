#!/usr/bin/env python3
"""
NEW-CATEGORY PREFLIGHT — is a category READY to run the 9 use cases?
Turns the "silent empty output" trap into a loud, clear checklist. Checks every config + data file each UC needs
and prints ✅ ready / ⚠️ quality-gap / ❌ blocker, with the exact step to fix each miss. Exit code 1 if any BLOCKER.

Run:  GARUDA_CATEGORY=<cat> python3 preflight.py        (one category)
      python3 preflight.py --all                        (summary for every configured category)
"""
import os, sys, json, glob, csv
import subcategories as SC

ROOT = SC.ROOT
VEDA = os.path.join(ROOT, "garuda-veda")
APPS = ("blinkit", "instamart", "zepto")

def _load(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default

def check(cat):
    """Return (blockers, warnings, lines) for one category."""
    lines, blockers, warnings = [], [], []
    def ok(m):   lines.append(f"   ✅ {m}")
    def warn(m): lines.append(f"   ⚠️  {m}"); warnings.append(m)
    def bad(m):  lines.append(f"   ❌ {m}"); blockers.append(m)

    catdir = os.path.join(ROOT, "garuda-intel", cat)

    # 1) usecase-config (benchmark_unit + unit_mult)
    ucfg = _load(os.path.join(VEDA, "usecase-config.json"), {}).get("categories", {})
    if cat in ucfg and ucfg[cat].get("benchmark_unit") and ucfg[cat].get("unit_mult"):
        ok(f"usecase-config: unit={ucfg[cat]['benchmark_unit']} mult={ucfg[cat]['unit_mult']}")
    else:
        bad("usecase-config.json missing this category (add benchmark_unit + unit_mult) — load() will refuse")

    # 2) subcategories.py CONFIG (subs)
    subs = [k for k, v in SC.CONFIG.items() if v.get("category") == cat]
    if subs:
        ok(f"subcategories.py: {len(subs)} subcategories mapped")
    else:
        bad("subcategories.py CONFIG has NO subcategories for this category → 0 products (silent empty)")

    # 3) clean data + 4) normalized.json + 6) segments — per subcat
    data_subs = seg_subs = norm_subs = 0
    for sub in subs:
        D = SC.out_dir(sub)
        if any(os.path.exists(os.path.join(D, f"{a}_clean.json")) for a in APPS): data_subs += 1
        if os.path.exists(os.path.join(D, "normalized.json")): norm_subs += 1
        if os.path.exists(os.path.join(catdir, f"_segments_{sub}.json")): seg_subs += 1
    if subs:
        (ok if data_subs == len(subs) else bad)(f"clean data (Part 1): {data_subs}/{len(subs)} subcats have {{app}}_clean.json")
        (ok if norm_subs == len(subs) else warn)(f"normalized.json (Part 2): {norm_subs}/{len(subs)} subcats (missing → those subcats DROPPED from load_all)")
        (ok if seg_subs == len(subs) else bad)(f"_segments_*.json (Part 3 classify): {seg_subs}/{len(subs)} subcats (missing → UC1/UC10/Pack-size get nothing)")

    # 3b) RAW → CLEAN INTEGRITY (Task-1 audit) — the clean data must faithfully represent Akash's raw scrape.
    #     Enforced here so a NEW category / NEW raw drop can't ship until proven lossless. Run when raw changes:
    #     python3 audit_raw_to_clean.py   (also produces the empty-field report via audit_empty_fields.py).
    rtc = os.path.join(catdir, "RAW_TO_CLEAN_AUDIT.csv")
    if not os.path.exists(rtc):
        warn("RAW_TO_CLEAN_AUDIT.csv missing — run audit_raw_to_clean.py to PROVE raw→clean loses nothing (Task-1 gate)")
    else:
        arows = list(csv.DictReader(open(rtc)))
        missed = sum(int(r.get("MISSED", 0) or 0) for r in arows)
        fdrop = sum(int(r.get("field_dropped", 0) or 0) for r in arows)
        fmis = sum(int(r.get("field_mismatch", 0) or 0) for r in arows)
        if missed or fdrop or fmis:
            bad(f"raw→clean integrity FAILED: {missed} products MISSED · {fdrop} fields dropped · {fmis} mismatched "
                f"(re-check the extractor; see RAW_TO_CLEAN_AUDIT.csv)")
        else:
            ok(f"raw→clean integrity: {len(arows)} platform×subcat rows all faithful (0 lost / 0 dropped / 0 mismatch)")

    # 4b) CROSS-APP MATCHES (_shown_groups) — needed for UC2/UC5/UC11 (they compare the SAME product across apps).
    #     Segments alone only power the load_all UCs (UC1/UC4/UC10/Pack-size/Platform). This gap was found onboarding
    #     chocolates (2026-07-13): segments existed → preflight said READY, but UC2/5/11 were empty (no matcher run).
    match_subs = sum(1 for sub in subs if os.path.exists(os.path.join(SC.out_dir(sub), "_shown_groups.json")))
    if subs:
        (ok if match_subs else warn)(f"_shown_groups.json (cross-app MATCHER): {match_subs}/{len(subs)} subcats — "
                                     f"WITHOUT it UC2 (parity), UC5 (fake-MRP), UC11 (availability) produce 0 (run the matcher: mapper.py → judge → certify)")

    # 4c) MATCHED_PRODUCTS.html — the visual proof page (every certified match with images + link + reason).
    #     MANDATORY for every category (Roshan, 2026-07-13): once matches are certified you MUST build the page a
    #     human can eyeball. Missed for chocolates → flagged. Build it: GARUDA_CATEGORY=<cat> python3 make_matched_page.py
    if match_subs:
        (ok if os.path.exists(os.path.join(catdir, "MATCHED_PRODUCTS.html")) else warn)(
            "MATCHED_PRODUCTS.html (visual match-proof page) — matches are certified but the page isn't built "
            "(run make_matched_page.py) — MANDATORY per category")

    # 5) brand aliases
    (ok if os.path.exists(os.path.join(catdir, "_brand_aliases.json")) else warn)(
        "_brand_aliases.json (missing → brands not canonicalized: share splits, self-compare risk)")

    # 7) size standards
    ss = _load(os.path.join(VEDA, "uc_rules.json"), {}).get("size_standards", {}).get(cat)
    (ok if ss else warn)("size_standards in uc_rules.json (missing → no size snapping → fragmented rival matching; run size_strategy.py)")

    # 8) quality assets — families / parents / scope (warnings, not blockers)
    fam = _load(os.path.join(VEDA, "segment_families.json"), {}).get("families", {})
    seg_types = set()
    for sub in subs:
        for c in _load(os.path.join(catdir, f"_segments_{sub}.json"), []) or []:
            # skip the "other" catch-all: it's DELIBERATELY unmapped (a junk bucket of unrelated items —
            # mapping it to a family would let e.g. papad cross-compare with mukhwas; the bad-match the UC1
            # skeptic flagged, 2026-07-13). Only real segment types should count toward family coverage.
            if c.get("type") and c["type"] not in ("exclude", "other"): seg_types.add(c["type"])
    covered = sum(1 for t in seg_types if t in fam)
    if seg_types:
        (ok if covered == len(seg_types) else warn)(f"segment_families coverage: {covered}/{len(seg_types)} types mapped (unmapped → weaker UC10 flavour-gaps)")
    (ok if os.path.exists(os.path.join(catdir, "_scope.json")) else warn)("_scope.json (optional — no out-of-category filter until built)")

    # 9) verdict files — informational (double-verify holds until judges run)
    gv = [f for f in ("_uc1_match_verdicts.json", "_smalluc_verdicts.json") if os.path.exists(os.path.join(ROOT, "garuda-intel", f))]
    lines.append(f"   ℹ️  double-verify: judgment UCs show ~0 until the AI judge passes run for this category "
                 f"(global verdict files present: {len(gv)}/2, but keyed per-category)")
    return blockers, warnings, lines

def report(cat):
    b, w, lines = check(cat)
    print(f"\n=== PREFLIGHT: {cat} ===")
    for l in lines: print(l)
    verdict = "❌ NOT READY — fix blockers before running the use cases" if b else (
              "🟡 READY (with quality gaps — will run, results degraded)" if w else "✅ READY")
    print(f"\n   VERDICT: {verdict}   (blockers: {len(b)} · quality gaps: {len(w)})")
    return 1 if b else 0

if __name__ == "__main__":
    if "--all" in sys.argv:
        cats = sorted(set(v.get("category") for v in SC.CONFIG.values() if v.get("category")) |
                      set(json.load(open(os.path.join(VEDA, "usecase-config.json")))["categories"].keys()))
        rc = 0
        for c in cats: rc |= report(c)
        sys.exit(rc)
    else:
        sys.exit(report(os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")))

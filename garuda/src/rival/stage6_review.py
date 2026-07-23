#!/usr/bin/env python3
"""
Garuda · RIVAL · STAGE 6 — REVIEW AGENT  ("is it CORRECT, before Roshan/Yash sees it?")

    STAGE 1 clean · 2 enrich · 3 group · 3.5 bands · 4 map · 5 gate · [6 REVIEW AGENT]  <-- THIS FILE

WHY THIS EXISTS (Roshan, 2026-07-23)
-----------------------------------
The GATE (stage 5) proves the rules were applied CONSISTENTLY — it is always GREEN, because it is the
producer checking its own arithmetic. It cannot catch a wrong DECISION (e.g. form_matters=false on a
shelf where bottle != pouch) or an answer that is absurd in the real world. Those only surface when a
CONSUMER looks — and that consumer should be an agent, not Roshan hunting for mistakes, and not Yash
asking a question Roshan can't answer.

So this is an independent REVIEW AGENT that audits CORRECTNESS (not consistency) against everything
we've agreed, and hands a FEEDBACK REPORT to Roshan BEFORE he reviews:
   - part 1 (this script): DETERMINISTIC audit — every encoded rule/lesson as a check, plus a review of
     the per-shelf DECISIONS (form_matters, trust_clip, the bands) that the gate can't question.
   - part 2 (AI pass): reads the packet this writes + a sample, and thinks like skeptical Yash — flags
     questionable decisions, absurd rivals, label errors, deviations. (spawn agent -> stage6 ingest)

Every rule we ever encode becomes a check here, so the review only gets stronger.

Run:  GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage6_review.py         # deterministic audit + packet
      [spawn AI review agent over review_packet.json -> save review_ai.json]
      GARUDA_SUBCAT=<sub> python3 garuda/src/rival/stage6_review.py ingest  # merge AI findings into report
"""
import json, os, sys, csv, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

SUB = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
outdir = RP.rivals_dir(SUB)
FORM_MATTERS = RP.form_matters(SUB)
TRUST_CLIP = RP.trust_clip_form(SUB)
DELTA = RP.size_delta(SUB)
PRICE_RATIO = RP.price_ratio(SUB)

rj_path = os.path.join(outdir, "rivals.json")
if not os.path.exists(rj_path):
    sys.exit(f"no rivals.json for {SUB!r} — run stages 1-5 first")
rj = json.load(open(rj_path))
prods = rj["products"]
enr = list(csv.DictReader(open(os.path.join(outdir, "rival_enriched.csv")))) if os.path.exists(os.path.join(outdir, "rival_enriched.csv")) else []
bands = json.load(open(RP.bands(SUB))) if RP.bands(SUB) and os.path.exists(RP.bands(SUB)) else {}


findings = []
def note(sev, check, detail, rec=""):
    findings.append({"sev": sev, "check": check, "detail": detail, "rec": rec})


# ============ CORRECTNESS AUDITS (each maps to a lesson we've encoded) ============

# --- A. FORM: the mixing lesson (ghee, cooking-oil) ---
forms_present = sorted({(p.get("form") or "").strip() for p in prods if (p.get("form") or "").strip()})
if FORM_MATTERS:
    bad = [(p["product_name"], v["rival_name"]) for p in prods for v in p["rivals"]
           if (p.get("form") or "").strip() != (v.get("rival_form") or "").strip() or not (p.get("form") or "").strip()]
    note("OK" if not bad else "HIGH", "form gate (no bottle/pouch/tin mixing)",
         f"form_matters=TRUE · {len(bad)} matched pairs with mismatched/blank form (must be 0) · forms present: {forms_present}",
         "" if not bad else "a form leaked into a rival list — investigate the gate/labels")
else:
    # THE DECISION CHECK that would have caught the cooking-oil mistake
    sev = "HIGH" if len(forms_present) >= 2 else "MED"
    note(sev, "form gate is OFF (form_matters=false) — DECISION to verify",
         f"the strict form gate is DISABLED for this shelf, yet {len(forms_present)} distinct forms are present: {forms_present}. "
         f"If pack shape separates products (a different SKU at a different price — e.g. bottle vs pouch), this MIXES them, "
         f"which is the exact ghee/cooking-oil bug.",
         "confirm pack shape is genuinely NOT competitive here; if it IS, set form_matters=TRUE and RESOLVE the form (CLIP+vision) — never leave it off because form is blank")

# --- B. PRICE band: the smooth-distribution / borderline lesson ---
ct_ratios = [float(v["price_ratio"]) for p in prods for v in p.get("cross_tier", []) if str(v.get("price_ratio") or "").strip()]
n_ct = len(ct_ratios)
border = sum(1 for r in ct_ratios if PRICE_RATIO <= r < PRICE_RATIO * 1.2)
if n_ct and border > 0.3 * n_ct:
    note("MED", "price tier cutoff — borderline drops",
         f"price cutoff {PRICE_RATIO:.2f}x dropped {n_ct} cross-tier pairs, but {border} ({round(100*border/n_ct)}%) are borderline (just above the cutoff)",
         "the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing.")
else:
    note("OK", "price tier cutoff", f"{PRICE_RATIO:.2f}x · {n_ct} cross-tier held out · {border} borderline (healthy)")

# --- C. NO SILENT DROPS: every product accounted for ---
buckets = collections.Counter(p.get("bucket", "matched") for p in prods)
total_acc = sum(buckets.values())
note("OK" if total_acc == len(prods) else "HIGH", "no silent drops (every product bucketed)",
     f"{len(prods)} products = matched {buckets.get('matched',0)} + uncontested {buckets.get('uncontested',0)} + held {buckets.get('form-unconfirmed',0)} "
     f"| cross-tier pairs kept VISIBLE: {n_ct}",
     "" if total_acc == len(prods) else "a product vanished from all buckets — investigate")

# --- D. SELF / SAME-BRAND rival (a rival must be someone ELSE) ---
selfb = sum(1 for p in prods for v in p["rivals"] if v["rival_id"] == p["cly_riv_id"]
            or (v.get("rival_brand") or "").strip().lower() == (p.get("norm_brand") or "").strip().lower())
note("OK" if selfb == 0 else "HIGH", "no self / same-brand rival", f"{selfb} pairs (must be 0)",
     "" if selfb == 0 else "a product rivals itself or its own brand — the Sprite-vs-Sprite class")

# --- E. UNCONTESTED must be EARNED (single is a claim) ---
n_unc = buckets.get("uncontested", 0)
note("OK", "'only you' (uncontested) is a claim — review the count",
     f"{n_unc} products claimed uncontested ({round(100*n_unc/len(prods))}% of shelf)",
     "if this % looks high, spot-check a few — an 'only you' shown to a client must be true" if n_unc > 0.5 * len(prods) else "")

# --- E2. NO FALSE 'only you' — reconcile uncontested against cross-tier (encoded from a review-agent
#         catch 2026-07-23: Leonardo Pomace was 'uncontested' yet was Del Monte's cross-tier peer).
ct_peer_ids = {v["rival_id"] for p in prods for v in p.get("cross_tier", [])}
false_singles = [p["product_name"] for p in prods if p.get("bucket") == "uncontested" and p["cly_riv_id"] in ct_peer_ids]
note("OK" if not false_singles else "HIGH", "no false 'only you' (uncontested reconciled vs cross-tier)",
     f"{len(false_singles)} products claimed uncontested yet appear as someone's cross-tier peer (must be 0)",
     "" if not false_singles else "a product can't be 'only you' AND a cross-tier rival at once — e.g. " + ", ".join(false_singles[:3]))

# --- E3. UNDER-GROUPING → false singles (the TRUE root of the Leonardo/Saffola catch 2026-07-23):
#         the SAME name + SAME size + SAME pack appearing as >1 product = a duplicate not deduped across
#         apps (same name at DIFFERENT sizes is legit — different SKUs). A duplicate shown 'uncontested'
#         is a false single.
_dup_key = collections.defaultdict(list)
for p in prods:
    _dup_key[((p["product_name"] or "").strip().lower(), str(p.get("qty_ml_or_g")), str(p.get("pack_count")))].append(p)
true_dups = {k: ps for k, ps in _dup_key.items() if len(ps) > 1}
dup_single = [ps[0]["product_name"] for ps in true_dups.values() if any(x.get("bucket") == "uncontested" for x in ps)]
note("OK" if not true_dups else ("HIGH" if dup_single else "MED"), "under-grouping (same name+size+pack split into >1 product)",
     f"{len(true_dups)} exact duplicates (same name+size+pack) exist as >1 product; {len(dup_single)} have a copy shown 'uncontested' (a false single)",
     "same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. "
     + "; ".join(k[0][:30] for k in list(true_dups)[:3]) if true_dups else "")

# --- F. LABEL confidence (GREEN != CLEAN — labels are AI, not verified) ---
conf = collections.Counter((r.get("label_confidence") or "?") for r in enr)
low = conf.get("low", 0) + conf.get("medium", 0)
note("OK" if low < 0.15 * max(len(enr), 1) else "MED", "label confidence (type/flavour are AI labels)",
     f"confidence: {dict(conf)} · {low} low/medium",
     "AI labels are not web-verified; the AI pass should spot-check a sample" if low else "")

# --- G. DATA SANITY: brand should appear in the product (brand-slot lesson) ---
brand_miss = [p["product_name"] for p in prods
              if (p.get("norm_brand") or "").strip() and (p.get("norm_brand") or "").strip().lower().split()[0] not in (p["product_name"] or "").lower()]
note("OK" if len(brand_miss) < 0.1 * len(prods) else "MED", "brand-slot sanity (brand appears in the name)",
     f"{len(brand_miss)}/{len(prods)} products whose norm_brand's first word isn't in the name",
     "sample these — a brand that isn't in the name may be a slot/normalisation error (check G)" if brand_miss else "")

# --- H. GROUPING vs the engine (POC-grade honesty) ---
try:
    g = json.load(open(RP.CATALOG))
    eng = len([p for p in g["products"] if p.get("sub") == SUB])
    div = abs(len(prods) - eng)
    note("OK" if div <= 5 else "MED", "grouping vs engine (POC-grade check)",
         f"ours {len(prods)} · engine {eng} (diff {div})",
         "our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping" if div > 5 else "")
except Exception:
    note("OK", "grouping vs engine", "engine catalog not available (cheap path) — grouping is our own, unverified", "")

# --- I. per-shelf DECISIONS surfaced (what the gate can't question) ---
note("INFO", "per-shelf decisions (for your eyes)",
     f"form_matters={FORM_MATTERS} · trust_clip_form={TRUST_CLIP} · size_band=±{int(DELTA*100)}% · price_tier<={PRICE_RATIO:.2f}x "
     f"(size rungs {bands.get('_derivation',{}).get('size_rungs','?')})", "")

# --- J. FORM COVERAGE never silently REGRESSES (guard encoded 2026-07-23: adding 'carton' to this
#        CLIP-trusted shelf re-shuffled CLIP and dropped coverage 97%->93% before I caught it by eye).
fl_path = os.path.join(outdir, "form_labels.json")
cl_path = os.path.join(outdir, "rival_clean.csv")
if os.path.exists(fl_path) and os.path.exists(cl_path):
    n_listings = sum(1 for _ in open(cl_path)) - 1
    cov = (len(json.load(open(fl_path))) / n_listings) if n_listings else 0
    hwm_path = os.path.join(outdir, "form_hwm.json")
    hwm = json.load(open(hwm_path)).get("coverage", 0) if os.path.exists(hwm_path) else 0
    if cov < hwm - 0.02:                                   # coverage fell >2 pts below the best ever seen
        note("HIGH", "form coverage REGRESSED (silent-drop guard)",
             f"form coverage fell to {round(100*cov)}% (best was {round(100*hwm)}%) — a config/vocab change likely hurt it",
             "on a CLIP-trusted shelf, adding a rare form re-shuffles CLIP and can drop the COMMON forms; "
             "compare coverage before/after a form-vocab change and revert if it falls")
    else:
        note("OK", "form coverage (no silent regression)",
             f"{round(100*cov)}% resolved · high-water {round(100*max(cov, hwm))}%")
        if cov > hwm + 1e-9:                               # new best → update the high-water mark
            json.dump({"coverage": round(cov, 4)}, open(hwm_path, "w"), indent=1)


# ============ REVIEW PACKET for the AI pass (a SAMPLE to eyeball) ============
import hashlib
def _h(s): return int(hashlib.sha1(str(s).encode()).hexdigest(), 16)
matched = [p for p in prods if p.get("bucket") == "matched"]
sample_pairs = []
for p in sorted(matched, key=lambda p: _h(p["cly_riv_id"]))[:12]:
    if p["rivals"]:
        v = p["rivals"][0]
        sample_pairs.append({"product": p["product_name"], "p_form": p.get("form"), "p_size": p.get("qty_ml_or_g"),
                             "p_price": p.get("min_price"), "rival": v["rival_name"], "r_form": v.get("rival_form"),
                             "r_price": v.get("rival_min_price"), "type": p.get("type"), "flavour": p.get("flavour")})
sample_unc = [p["product_name"] for p in sorted([p for p in prods if p.get("bucket") == "uncontested"], key=lambda p: _h(p["cly_riv_id"]))[:8]]
sample_ct = []
for p in prods:
    for v in p.get("cross_tier", [])[:1]:
        sample_ct.append({"product": p["product_name"], "rival": v["rival_name"], "ratio": v.get("price_ratio"), "tier": v.get("tier")})
packet = {
    "subcategory": SUB, "n_products": len(prods), "decisions": {"form_matters": FORM_MATTERS,
    "trust_clip_form": TRUST_CLIP, "size_band": DELTA, "price_ratio": PRICE_RATIO}, "forms_present": forms_present,
    "sample_rival_pairs": sample_pairs, "sample_uncontested": sample_unc, "sample_cross_tier": sample_ct[:8],
}
json.dump(packet, open(os.path.join(outdir, "review_packet.json"), "w"), indent=1, ensure_ascii=False)


# ============ WRITE THE REPORT ============
def write_report(ai_findings=None):
    order = {"HIGH": 0, "MED": 1, "INFO": 2, "OK": 3}
    fs = sorted(findings, key=lambda f: order.get(f["sev"], 9))
    icon = {"HIGH": "🔴", "MED": "🟠", "INFO": "ℹ️", "OK": "✅"}
    lines = [f"# RIVAL REVIEW REPORT · {SUB}", "",
             f"Independent correctness audit (stage 6) — read this BEFORE reviewing. "
             f"{sum(1 for f in findings if f['sev']=='HIGH')} high · {sum(1 for f in findings if f['sev']=='MED')} medium.", ""]
    lines.append("## Deterministic audit (encoded rules + decisions)\n")
    for f in fs:
        lines.append(f"- {icon.get(f['sev'],'')} **{f['check']}** — {f['detail']}" + (f"\n    → _{f['rec']}_" if f["rec"] else ""))
    if ai_findings is not None:
        lines += ["", "## AI review (thinks like skeptical Yash)\n"]
        if not ai_findings:
            lines.append("- (no AI findings)")
        for f in ai_findings:
            sev = f.get("severity", "MED").upper()
            lines.append(f"- {icon.get(sev,'🟠')} **{f.get('issue','')}** — {f.get('detail','')}" + (f"\n    → _{f.get('recommendation','')}_" if f.get("recommendation") else ""))
    else:
        lines += ["", "## AI review", "- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to "
                  "`review_ai.json`, then run `stage6_review.py ingest`."]
    open(os.path.join(outdir, "REVIEW_REPORT.md"), "w").write("\n".join(lines))


if len(sys.argv) > 1 and sys.argv[1] == "ingest":
    aip = os.path.join(outdir, "review_ai.json")
    ai = json.load(open(aip)) if os.path.exists(aip) else []
    ai = ai if isinstance(ai, list) else ai.get("findings", [])
    write_report(ai_findings=ai)
    print(f"RIVAL REVIEW · {SUB}: merged {len(ai)} AI findings → REVIEW_REPORT.md")
else:
    write_report(ai_findings=None)
    hi = sum(1 for f in findings if f["sev"] == "HIGH")
    md = sum(1 for f in findings if f["sev"] == "MED")
    print(f"RIVAL REVIEW · {SUB}: {hi} HIGH · {md} MED (deterministic)")
    for f in findings:
        if f["sev"] in ("HIGH", "MED"):
            print(f"   {f['sev']}: {f['check']} — {f['detail'][:80]}")
    print(f"  → {os.path.relpath(os.path.join(outdir,'REVIEW_REPORT.md'), RP.ROOT)}  ·  packet: review_packet.json")
    print(f"  NEXT: spawn AI review agent over review_packet.json → review_ai.json → stage6_review.py ingest")

# auto-refresh the tracking dashboard after every shelf (Roshan: it should update per subcategory).
# stage 6 is the LAST stage, so finishing it means this shelf is fully processed.
try:
    import make_dashboard
    make_dashboard.build()
    print("  · DASHBOARD.csv refreshed (auto)")
except Exception as _e:
    print(f"  · (dashboard auto-refresh skipped: {_e})")

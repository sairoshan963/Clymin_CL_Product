#!/usr/bin/env python3
"""
Garuda · RIVAL — DASHBOARD builder.

One row per subcategory so Roshan can track EVERYTHING at a glance:
  - WHERE:   category / subcategory
  - MAPPING ENGINE stages (the cheap path rival needs): ME·normalize · ME·embed
  - PER APP: listings on Blinkit / Instamart / Zepto
  - GROUPING (stage 3 transparency): listings → products, and COLLAPSED (how many duplicate listings merged)
  - RESULTS: rival_pairs · uncontested · held · cross_tier
  - STAGES:  a ✅ tick for every RIVAL pipeline stage passed (1..6)
  - STATUS:  gate GREEN/RED · review-agent 🔴HIGH · 🟠MED counts

Open DASHBOARD.csv in Excel/Sheets — the ✅ ticks show which stages are done. It reads the gate's
status marker (stage 5 writes it) so it's pure file-reads: fast, and safe to auto-refresh after any run.

Run: python3 garuda/src/rival/make_dashboard.py
"""
import os, sys, csv, json, glob, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

TICK, BLANK = "✅", ""
APPS = ["blinkit", "instamart", "zepto"]


def build():
    rows = []
    for cleanp in sorted(glob.glob(os.path.join(RP.RIVAL_INTEL, "*", "*", "rival_clean.csv"))):
        d = os.path.dirname(cleanp)
        sub = os.path.basename(d)
        cat = os.path.basename(os.path.dirname(d))
        listings = list(csv.DictReader(open(cleanp)))
        apps = collections.Counter((r.get("platform") or "?").strip().lower() for r in listings)

        def has(f):
            return TICK if os.path.exists(os.path.join(d, f)) else BLANK

        # --- MAPPING ENGINE (the cheap path rival reads) ---
        eng_dir = RP.subcat_dir(sub)
        me_norm = TICK if (RP.normalized(sub) and os.path.exists(RP.normalized(sub))) else BLANK
        me_embed = TICK if (eng_dir and os.path.exists(os.path.join(eng_dir, "_embeddings.npz"))) else BLANK

        # --- GROUPING (stage 3) + RESULTS from rivals.json ---
        prods = collapsed = pairs = unc = held = ct = ""
        if os.path.exists(os.path.join(d, "rivals.json")):
            rj = json.load(open(os.path.join(d, "rivals.json")))
            ps = rj["products"]
            b = collections.Counter(p.get("bucket", "matched") for p in ps)
            prods = len(ps)
            collapsed = len(listings) - len(ps)          # how many duplicate listings merged in stage 3
            pairs = sum(p["n_rivals"] for p in ps)
            unc = b.get("uncontested", 0)
            held = b.get("form-unconfirmed", 0)
            ct = sum(p.get("n_cross_tier", 0) for p in ps)

        # --- GATE status (read the marker stage 5 wrote — no re-run) ---
        gp = os.path.join(d, "gate_status.json")
        gate = ""
        if os.path.exists(gp):
            gate = "✅ GREEN" if json.load(open(gp)).get("status") == "GREEN" else "❌ RED"

        # --- REVIEW agent flags ---
        hi = md = ""
        rp = os.path.join(d, "REVIEW_REPORT.md")
        if os.path.exists(rp):
            t = open(rp).read(); hi = str(t.count("🔴")); md = str(t.count("🟠"))

        row = {"category": cat, "subcategory": sub, "total_listings": len(listings)}
        for a in APPS:
            row[a] = apps.get(a, 0)
        row.update({"products": prods, "collapsed": collapsed, "rival_pairs": pairs,
                    "uncontested": unc, "held": held, "cross_tier": ct,
                    # STAGES in pipeline flow order: mapping engine (M1·M2) → rival (R1..R6)
                    "M1·normalize": me_norm, "M2·embed": me_embed,
                    "R1·extract": has("rival_clean.csv"), "R2·enrich": has("rival_enriched.csv"),
                    "R3·group": has("rival_products.csv"), "R3.5·bands": has("bands.json"),
                    "R4·map": has("rivals.json"), "R5·gate": gate,
                    "R5·review_page": has("RIVAL_REVIEW.html"), "R6·review_agent": has("REVIEW_REPORT.md"),
                    "filter_page": has("FILTER_PAGE.html"), "review_HIGH": hi, "review_MED": md})
        rows.append(row)

    # grand TOTAL row across all subcategories (total listing count + rolled-up results)
    if rows:
        total = {"category": "TOTAL", "subcategory": f"({len(rows)} subcats)"}
        for c in ["total_listings"] + APPS + ["products", "collapsed", "rival_pairs", "uncontested", "held", "cross_tier"]:
            total[c] = sum(int(r[c]) for r in rows if str(r.get(c, "")).strip().lstrip("-").isdigit())
        rows.append(total)

    cols = (["category", "subcategory", "total_listings"] + APPS +
            ["products", "collapsed", "rival_pairs", "uncontested", "held", "cross_tier",
             "M1·normalize", "M2·embed",
             "R1·extract", "R2·enrich", "R3·group", "R3.5·bands", "R4·map", "R5·gate",
             "R5·review_page", "R6·review_agent", "filter_page", "review_HIGH", "review_MED"])
    out = os.path.join(RP.RIVAL_INTEL, "DASHBOARD.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return rows, out


if __name__ == "__main__":
    rows, out = build()
    print(f"RIVAL DASHBOARD · {len(rows)} subcategories → {os.path.relpath(out, RP.ROOT)}")
    for r in rows:
        print(f"  {r['category']}/{r['subcategory']:<13} {r['total_listings']:>4} listings "
              f"(B{r.get('blinkit',0)}/I{r.get('instamart',0)}/Z{r.get('zepto',0)}) → {r.get('products','')} products (collapsed {r.get('collapsed','')}) · "
              f"{r.get('rival_pairs','')} pairs · gate {r.get('R5·gate','')} · 🔴{r.get('review_HIGH','') or '-'} 🟠{r.get('review_MED','') or '-'}")

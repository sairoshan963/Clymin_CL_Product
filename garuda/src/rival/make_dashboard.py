#!/usr/bin/env python3
"""
Garuda · RIVAL — DASHBOARD builder.

One row per subcategory so Roshan can track EVERYTHING at a glance: where we are (category/subcategory),
how many listings on each app (Blinkit/Instamart/Zepto), the results (products/pairs/uncontested/held/
cross-tier), a ✅ TICK for each pipeline stage that has passed, the gate status, and the review-agent
flag counts. Open DASHBOARD.csv in Excel/Sheets — the ticks show which stages are done.

Run: python3 garuda/src/rival/make_dashboard.py
"""
import os, sys, csv, json, glob, subprocess, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rival_paths as RP

TICK, BLANK = "✅", ""
APPS = ["blinkit", "instamart", "zepto"]


def gate_status(sub, d):
    """Authoritative gate result — run stage5_gate (cheap) and read its exit code."""
    if not os.path.exists(os.path.join(d, "rivals.json")):
        return ""
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "stage5_gate.py")],
                       env=dict(os.environ, GARUDA_SUBCAT=sub), capture_output=True, text=True)
    return "✅ GREEN" if r.returncode == 0 else "❌ RED"


def review_counts(d):
    rp = os.path.join(d, "REVIEW_REPORT.md")
    if not os.path.exists(rp):
        return "", ""
    t = open(rp).read()
    return str(t.count("🔴")), str(t.count("🟠"))


rows = []
for cleanp in sorted(glob.glob(os.path.join(RP.RIVAL_INTEL, "*", "*", "rival_clean.csv"))):
    d = os.path.dirname(cleanp)
    sub = os.path.basename(d)
    cat = os.path.basename(os.path.dirname(d))
    listings = list(csv.DictReader(open(cleanp)))
    apps = collections.Counter((r.get("platform") or "?").strip().lower() for r in listings)

    def has(f):
        return TICK if os.path.exists(os.path.join(d, f)) else BLANK

    prods = pairs = unc = held = ct = ""
    if os.path.exists(os.path.join(d, "rivals.json")):
        rj = json.load(open(os.path.join(d, "rivals.json")))
        ps = rj["products"]
        b = collections.Counter(p.get("bucket", "matched") for p in ps)
        prods = len(ps)
        pairs = sum(p["n_rivals"] for p in ps)
        unc = b.get("uncontested", 0)
        held = b.get("form-unconfirmed", 0)
        ct = sum(p.get("n_cross_tier", 0) for p in ps)
    hi, md = review_counts(d)

    row = {"category": cat, "subcategory": sub, "listings": len(listings)}
    for a in APPS:
        row[a] = apps.get(a, 0)
    row.update({"products": prods, "rival_pairs": pairs, "uncontested": unc, "held": held, "cross_tier": ct,
                "1·extract": has("rival_clean.csv"), "2·enrich": has("rival_enriched.csv"),
                "3·group": has("rival_products.csv"), "3.5·bands": has("bands.json"),
                "4·map": has("rivals.json"), "5·gate": gate_status(sub, d),
                "5·review_page": has("RIVAL_REVIEW.html"), "6·review_agent": has("REVIEW_REPORT.md"),
                "review_HIGH": hi, "review_MED": md})
    rows.append(row)

cols = (["category", "subcategory", "listings"] + APPS +
        ["products", "rival_pairs", "uncontested", "held", "cross_tier",
         "1·extract", "2·enrich", "3·group", "3.5·bands", "4·map", "5·gate",
         "5·review_page", "6·review_agent", "review_HIGH", "review_MED"])
out = os.path.join(RP.RIVAL_INTEL, "DASHBOARD.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)

print(f"RIVAL DASHBOARD · {len(rows)} subcategories → {os.path.relpath(out, RP.ROOT)}")
for r in rows:
    print(f"  {r['category']}/{r['subcategory']:<12} {r['listings']:>4} listings "
          f"(B{r['blinkit']}/I{r['instamart']}/Z{r['zepto']}) · {r['products']} products · "
          f"{r['rival_pairs']} pairs · gate {r['5·gate']} · review 🔴{r['review_HIGH']} 🟠{r['review_MED']}")

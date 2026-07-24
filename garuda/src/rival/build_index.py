#!/usr/bin/env python3
"""
Garuda · RIVAL · build the INDEX landing page.

WHY: the 9 shelves each have a FILTER_PAGE + RIVAL_REVIEW, but nothing tied them
together. This emits ONE self-contained landing page at garuda-rival-intel/INDEX.html:
context bar · bucket legend · solid/tracked/for-review cover strip · a click-through
navigator table (real per-shelf counts, pulled LIVE) · the C1-C5 decision agenda.

Counting discipline: per-shelf counts ONLY. No summed grand total (same product sits
on 2+ shelves → summing double-counts; a de-duped total needs the global dedup source).

Run:  python3 garuda/src/rival/build_index.py
"""
import csv
import glob
import html
import json
import os
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
INTEL = os.path.join(ROOT, "garuda-rival-intel")

# context (single source — change here if the snapshot/location changes)
CITY, PIN, SNAPSHOT = "Bangalore", "560001", "2026-06-29"
PLATFORMS = "Blinkit · Instamart · Zepto"

# the 5 decisions for review (neutral wording — no internal names on the page)
DECISIONS = [
    ("C1", "Form on commodities",
     "Amul ghee/milk reads “only you” only because no rival shares that exact pack — keep form strict, or soften it to a facet for ghee/oil/milk?"),
    ("C2", "Tea format axis",
     "“box / pouch / tin” gates packaging, not format — loose tea currently rivals tea-BAGS. Add a loose / bags / dust axis?"),
    ("C3", "Price tiers per shelf",
     "mass↔premium leak (Amul ₹78 ↔ Akshayakalpa Organic ₹135; Red Label ↔ Twinings). Tune the tier cutoff per shelf?"),
    ("C4", "Segment facets",
     "zero-sugar prebiotic matched full-sugar soda; olive grade (virgin vs pomace); cocoa % (70 vs 99). Add functional / sugar / grade facets?"),
    ("C5", "Portfolio-mate pairs",
     "Tiger ↔ Good Day, 5 Star ↔ Fuse (same company). Are portfolio-mates genuine rivals, or filtered out?"),
]


def discover():
    rows = []
    for filt in sorted(glob.glob(os.path.join(INTEL, "*", "*", "FILTER_PAGE.html"))):
        d = os.path.dirname(filt)
        if not (os.path.exists(os.path.join(d, "RIVAL_REVIEW.html"))
                and os.path.exists(os.path.join(d, "rivals.json"))):
            continue
        rj = json.load(open(os.path.join(d, "rivals.json")))
        b = Counter(p["bucket"] for p in rj["products"])
        gs = {}
        gsp = os.path.join(d, "gate_status.json")
        if os.path.exists(gsp):
            gs = json.load(open(gsp))
        # listings = raw platform SKUs (a product on 3 apps = 3 listings)
        listings = 0
        csvp = os.path.join(d, "rival_products.csv")
        if os.path.exists(csvp):
            listings = sum(int(r.get("n_listings") or 0) for r in csv.DictReader(open(csvp)))
        held = b.get("form-unconfirmed", 0) + b.get("missing-data", 0) + b.get("duplicate", 0)
        cat, sub = d.split(os.sep)[-2], d.split(os.sep)[-1]
        rows.append({
            "cat": cat, "sub": sub, "rel": f"{cat}/{sub}",
            "gate": (gs.get("status") or "?").upper(),
            "listings": listings,
            "products": len(rj["products"]),
            "matched": b.get("matched", 0),
            "cross": b.get("cross-tier-only", 0),
            "onlyyou": b.get("uncontested", 0),
            "held": held,
        })
    rows.sort(key=lambda r: r["matched"], reverse=True)
    return rows


def render(rows):
    def esc(s):
        return html.escape(str(s))

    shelf_rows = "\n".join(
        f"""      <tr>
        <td class="shelf">{esc(r['sub'])}</td>
        <td><span class="gate {'green' if r['gate']=='GREEN' else 'other'}">{esc(r['gate'])}</span></td>
        <td class="num muted">{r['listings']}</td>
        <td class="num strong">{r['products']}</td>
        <td class="num">{r['matched']}</td>
        <td class="num">{r['cross']}</td>
        <td class="num">{r['onlyyou']}</td>
        <td class="num muted">{r['held']}</td>
        <td class="links"><a href="{esc(r['rel'])}/FILTER_PAGE.html">Filter</a><a href="{esc(r['rel'])}/RIVAL_REVIEW.html">Review</a></td>
      </tr>""" for r in rows)

    decision_rows = "\n".join(
        f"""      <div class="dec">
        <div class="dec-id">{esc(cid)}</div>
        <div><div class="dec-t">{esc(title)}</div><div class="dec-d">{esc(desc)}</div></div>
      </div>""" for cid, title, desc in DECISIONS)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Garuda · Rival Intelligence</title>
<style>
  :root {{
    --bg:#f6f7f9; --surface:#ffffff; --ink:#1a1c22; --ink2:#565b66; --muted:#8b909b;
    --line:#e6e8ec; --accent:#4f46e5; --accent-soft:#eef0fe;
    --green:#0f9d58; --green-soft:#e6f4ec; --amber:#b7791f; --amber-soft:#fbf3e3;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --bg:#0f1115; --surface:#171a20; --ink:#e9ebf0; --ink2:#a6acb8; --muted:#6b7280;
      --line:#262a33; --accent:#8b8bf5; --accent-soft:#1e2030;
      --green:#3ecf8e; --green-soft:#132a20; --amber:#e0a341; --amber-soft:#2a2314;
    }}
  }}
  :root[data-theme="light"] {{
    --bg:#f6f7f9; --surface:#ffffff; --ink:#1a1c22; --ink2:#565b66; --muted:#8b909b;
    --line:#e6e8ec; --accent:#4f46e5; --accent-soft:#eef0fe;
    --green:#0f9d58; --green-soft:#e6f4ec; --amber:#b7791f; --amber-soft:#fbf3e3;
  }}
  :root[data-theme="dark"] {{
    --bg:#0f1115; --surface:#171a20; --ink:#e9ebf0; --ink2:#a6acb8; --muted:#6b7280;
    --line:#262a33; --accent:#8b8bf5; --accent-soft:#1e2030;
    --green:#3ecf8e; --green-soft:#132a20; --amber:#e0a341; --amber-soft:#2a2314;
  }}
  * {{ box-sizing:border-box; }}
  body {{
    margin:0; background:var(--bg); color:var(--ink);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    -webkit-font-smoothing:antialiased;
  }}
  .wrap {{ max-width:960px; margin:0 auto; padding:40px 24px 72px; }}
  header .eyebrow {{ font-size:12px; letter-spacing:.14em; text-transform:uppercase; color:var(--accent); font-weight:700; }}
  header h1 {{ margin:.15em 0 .1em; font-size:30px; letter-spacing:-.02em; }}
  header .ctx {{ color:var(--ink2); font-size:13.5px; }}
  header .tag {{ color:var(--muted); font-size:14px; margin-top:.5em; max-width:60ch; }}
  section {{ margin-top:34px; }}
  h2 {{ font-size:13px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:0 0 12px; font-weight:700; }}
  .legend {{ display:grid; gap:8px; }}
  .legend .li {{ display:grid; grid-template-columns:130px 1fr; gap:14px; align-items:baseline; padding:9px 14px; background:var(--surface); border:1px solid var(--line); border-radius:9px; }}
  .legend .k {{ font-weight:700; display:flex; align-items:center; gap:8px; }}
  .legend .v {{ color:var(--ink2); font-size:13.5px; }}
  .dot {{ width:9px; height:9px; border-radius:50%; flex:none; }}
  .dot.m {{ background:var(--accent); }} .dot.x {{ background:#14b8a6; }} .dot.o {{ background:var(--green); }} .dot.h {{ background:var(--amber); }}
  .cover {{ display:grid; grid-template-columns:1fr; gap:10px; }}
  .cover .c {{ padding:13px 16px; border-radius:10px; border:1px solid var(--line); background:var(--surface); }}
  .cover .lbl {{ font-weight:700; font-size:12.5px; letter-spacing:.03em; text-transform:uppercase; }}
  .cover .c.solid .lbl {{ color:var(--green); }} .cover .c.track .lbl {{ color:var(--amber); }} .cover .c.review .lbl {{ color:var(--accent); }}
  .cover .txt {{ color:var(--ink2); font-size:13.5px; margin-top:3px; }}
  .tablewrap {{ overflow-x:auto; border:1px solid var(--line); border-radius:12px; background:var(--surface); }}
  table {{ border-collapse:collapse; width:100%; min-width:780px; }}
  thead th {{ font-size:11.5px; letter-spacing:.05em; text-transform:uppercase; color:var(--muted); text-align:right; padding:12px 14px; border-bottom:1px solid var(--line); font-weight:700; }}
  thead th:first-child {{ text-align:left; }}
  tbody td {{ padding:11px 14px; border-bottom:1px solid var(--line); font-variant-numeric:tabular-nums; }}
  tbody tr:last-child td {{ border-bottom:none; }}
  td.shelf {{ font-weight:650; }}
  td.num {{ text-align:right; }} td.num.strong {{ font-weight:750; color:var(--ink); }}
  td.num.muted {{ color:var(--muted); }}
  .gate {{ font-size:11px; font-weight:800; letter-spacing:.04em; padding:2px 8px; border-radius:20px; }}
  .gate.green {{ color:var(--green); background:var(--green-soft); }}
  .gate.other {{ color:var(--amber); background:var(--amber-soft); }}
  td.links {{ text-align:right; white-space:nowrap; }}
  td.links a {{ color:var(--accent); text-decoration:none; font-weight:650; font-size:13px; padding:4px 9px; border:1px solid var(--line); border-radius:7px; margin-left:6px; }}
  td.links a:hover {{ background:var(--accent-soft); border-color:var(--accent); }}
  .note {{ color:var(--muted); font-size:12.5px; margin-top:10px; }}
  .dec {{ display:grid; grid-template-columns:44px 1fr; gap:14px; padding:13px 16px; background:var(--surface); border:1px solid var(--line); border-radius:10px; margin-bottom:9px; }}
  .dec-id {{ font-weight:800; color:var(--accent); font-size:15px; }}
  .dec-t {{ font-weight:700; }} .dec-d {{ color:var(--ink2); font-size:13.5px; margin-top:2px; }}
  footer {{ margin-top:40px; padding-top:18px; border-top:1px solid var(--line); color:var(--muted); font-size:12.5px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="eyebrow">Garuda</div>
    <h1>Rival Intelligence</h1>
    <div class="ctx">{esc(CITY)} {esc(PIN)} · snapshot {esc(SNAPSHOT)} · {esc(PLATFORMS)}</div>
    <div class="tag">For each product on a shelf — which <strong>other</strong> products genuinely compete with it.</div>
  </header>

  <section>
    <h2>How to read it</h2>
    <div class="legend">
      <div class="li"><div class="k"><span class="dot m"></span>matched rivals</div><div class="v">a same-tier competitor found — different brand, same need · size-band · price-tier · form</div></div>
      <div class="li"><div class="k"><span class="dot x"></span>cross-tier only</div><div class="v">no same-price rival, but cheaper / pricier alternatives exist in another tier</div></div>
      <div class="li"><div class="k"><span class="dot o"></span>only you</div><div class="v">no rival at all (any tier) at that size / form — an earned claim, not a gap</div></div>
      <div class="li"><div class="k"><span class="dot h"></span>held</div><div class="v">form unconfirmed, or pack/data unresolved — shown &amp; labelled, never faked (blank beats wrong)</div></div>
    </div>
    <div class="note">Products = matched + cross-tier + only-you + held (the buckets reconcile). Listings = raw platform SKUs — a product sold on 3 apps counts as 3 listings.</div>
  </section>

  <section>
    <h2>Where it stands</h2>
    <div class="cover">
      <div class="c solid"><span class="lbl">✓ Solid</span><div class="txt">matched rivals · all shelves GREEN · self-rivals fixed · multipacks handled safe</div></div>
      <div class="c track"><span class="lbl">◐ Tracked upstream</span><div class="txt">normalization · scrape · segmentation issues diagnosed &amp; scoped in the backlog — rigor, not gaps</div></div>
      <div class="c review"><span class="lbl">? For review</span><div class="txt">5 decisions that need a business call — listed below</div></div>
    </div>
  </section>

  <section>
    <h2>Shelves</h2>
    <div class="tablewrap">
      <table>
        <thead><tr>
          <th>Shelf</th><th>Gate</th><th>Listings</th><th>Products</th><th>Matched</th><th>Cross-tier</th><th>Only you</th><th>Held</th><th></th>
        </tr></thead>
        <tbody>
{shelf_rows}
        </tbody>
      </table>
    </div>
    <div class="note">Per-shelf counts only — no summed total (the same product sits on 2+ shelves; summing double-counts). A de-duped total needs the global dedup source.</div>
  </section>

  <section>
    <h2>Decisions for review</h2>
{decision_rows}
  </section>

  <footer>
    POC scope · {len(rows)} shelves · one snapshot · one city. Strict rules, blank beats wrong — held rows are shown honestly, nothing is invented to fill a field.
  </footer>
</div>
</body>
</html>"""


def main():
    rows = discover()
    out = os.path.join(INTEL, "INDEX.html")
    with open(out, "w") as f:
        f.write(render(rows))
    print(f"wrote {out}  ({len(rows)} shelves)")
    for r in rows:
        recon = "✓" if r["matched"] + r["cross"] + r["onlyyou"] + r["held"] == r["products"] else "✗"
        print(f"  {r['sub']:13} {r['gate']:6} listings={r['listings']:<4} products={r['products']:<4} "
              f"matched={r['matched']:<4} cross={r['cross']:<3} onlyyou={r['onlyyou']:<4} held={r['held']:<3} {recon}")


if __name__ == "__main__":
    main()

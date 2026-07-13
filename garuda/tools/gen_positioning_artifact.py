#!/usr/bin/env python3
"""ONE browsable page for UC1 Price Benchmark (all subcategories, all categories) built from load_all.
Reads every UC1_PRICE_BENCHMARK.csv. Shows comparisons with 🟢 exact / 🟡 category badges,
filterable by category + match level, with per-subcategory white-space (no-rival) counts."""
import csv, glob, os, html, json

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
UNIT = {"cold-drinks-juices": "₹/L", "biscuits": "₹/100g", "chips-namkeen": "₹/100g", "chocolates": "₹/100g"}
APPS = ("blinkit", "instamart", "zepto")
OUT = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad/uc1_price_benchmark.html"

cats = {}
tot = {"prod": 0, "cmp": 0, "ex": 0, "cat": 0, "norr": 0}
# ONE file per category now (UC1_PRICE_BENCHMARK.csv); group by the subcategory COLUMN inside it.
for f in sorted(glob.glob(os.path.join(ROOT, "garuda-intel", "*", "UC1_PRICE_BENCHMARK.csv"))):
    cat = os.path.basename(os.path.dirname(f))
    bysub = {}
    for r in csv.DictReader(open(f)):
        bysub.setdefault(r.get("subcategory", "?"), []).append(r)
    for sub, rows in bysub.items():
        wr = [r for r in rows if r.get("n_platforms_compared") not in ("0", "", None)]
        tot["prod"] += len(rows); tot["cmp"] += len(wr)
        tot["ex"] += sum(1 for r in wr if r["match_level"] == "exact")
        tot["cat"] += sum(1 for r in wr if r["match_level"] == "category")
        tot["norr"] += len(rows) - len(wr)
        cats.setdefault(cat, []).append((sub, len(rows), wr, len(rows) - len(wr)))

def cell(r, u):
    out = []
    for a in APPS:
        rs = r.get(f"{a}_rs"); pct = r.get(f"{a}_vs_rivals_pct"); riv = r.get(f"{a}_cheapest_rival", "")
        if not rs: continue
        p = float(pct) if pct not in ("", None) else None
        cls = "flat" if p is None or abs(p) < 3 else ("up" if p > 0 else "down")
        badge = "—" if p is None else (f"+{p:.0f}%" if p > 0 else f"{p:.0f}%")
        out.append(f'<div class=app><span class=an>{a[:3].upper()}</span><span class=rs>{rs}{u}</span>'
                   f'<span class="pc {cls}">{badge}</span><span class=rv>{html.escape(riv)}</span></div>')
    return "".join(out)

sections = []
for cat in cats:
    u = UNIT.get(cat, "")
    subs_html = []
    for sub, nprod, wr, norr in sorted(cats[cat], key=lambda x: -len(x[2])):
        body = ""
        for r in sorted(wr, key=lambda r: (r["segment"], r["brand"])):
            ml = r.get("match_level", "")
            b = f'<span class="lvl {ml}">{"🟢" if ml=="exact" else "🟡"}</span>'
            body += (f'<tr data-ml="{ml}"><td class=prod>{b} <b>{html.escape(r["brand"])}</b>'
                     f'<span class=meta>{html.escape(r.get("segment",""))} · {html.escape(r.get("flavour",""))} · '
                     f'{r.get("unit_size","")}{"×"+r["pack_count"] if r.get("pack_count") not in ("1","") else ""}</span></td>'
                     f'<td class=cells>{cell(r,u)}</td></tr>')
        subs_html.append(
            f'<details class=sub><summary>{html.escape(sub)} '
            f'<span class=cnt>{len(wr)} rivals</span> <span class=ws>{norr} white-space</span></summary>'
            f'<table>{body or "<tr><td>(no comparisons — all white space)</td></tr>"}</table></details>')
    sections.append(f'<section data-cat="{cat}"><h2>{html.escape(cat)} <span class=uu>{u}</span></h2>{"".join(subs_html)}</section>')

catbtns = "".join(f'<button data-c="{c}">{c}</button>' for c in cats)
page = f"""<title>UC1 Price Benchmark — full view (all subcategories)</title>
<style>
:root{{--bg:#faf9f7;--fg:#1a1c1e;--mut:#6b7280;--line:#e6e3de;--card:#fff;--up:#c2410c;--down:#15803d;--flat:#9ca3af;--ac:#0e7490}}
@media(prefers-color-scheme:dark){{:root{{--bg:#14161a;--fg:#e8eaed;--mut:#9aa0a8;--line:#2a2e35;--card:#1b1e23;--up:#fb923c;--down:#4ade80;--flat:#6b7280;--ac:#22d3ee}}}}
:root[data-theme=dark]{{--bg:#14161a;--fg:#e8eaed;--mut:#9aa0a8;--line:#2a2e35;--card:#1b1e23;--up:#fb923c;--down:#4ade80;--flat:#6b7280;--ac:#22d3ee}}
:root[data-theme=light]{{--bg:#faf9f7;--fg:#1a1c1e;--mut:#6b7280;--line:#e6e3de;--card:#fff;--up:#c2410c;--down:#15803d;--flat:#9ca3af;--ac:#0e7490}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}}
.wrap{{max-width:1040px;margin:0 auto;padding:30px 18px 80px}}
h1{{font-size:25px;margin:0 0 4px;letter-spacing:-.02em}}.sub{{color:var(--mut);margin:0 0 22px}}
.stats{{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 20px}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 16px;flex:1;min-width:120px}}
.stat b{{font-size:22px;display:block;font-variant-numeric:tabular-nums}}.stat span{{color:var(--mut);font-size:12.5px}}
.note{{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--ac);border-radius:8px;padding:11px 15px;color:var(--mut);font-size:13px;margin:0 0 18px}}
.filters{{display:flex;gap:7px;flex-wrap:wrap;margin:0 0 20px}}
.filters button{{background:var(--card);border:1px solid var(--line);color:var(--fg);border-radius:20px;padding:5px 13px;cursor:pointer;font-size:12.5px}}
.filters button.on{{background:var(--ac);color:#fff;border-color:var(--ac)}}
section{{margin:0 0 22px}}h2{{font-size:16px;margin:0 0 10px;text-transform:capitalize;display:flex;gap:8px;align-items:baseline}}
h2 .uu{{font-size:12px;color:var(--mut);font-weight:400}}
details.sub{{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:0 0 8px;overflow:hidden}}
summary{{padding:11px 15px;cursor:pointer;font-weight:600;font-size:14px;text-transform:capitalize;display:flex;gap:10px;align-items:center}}
summary .cnt{{background:var(--ac);color:#fff;border-radius:20px;font-size:11px;padding:1px 9px;font-weight:600}}
summary .ws{{color:var(--mut);font-size:11.5px;font-weight:400}}
table{{width:100%;border-collapse:collapse}}
td{{padding:9px 15px;border-top:1px solid var(--line);vertical-align:top}}
.prod{{width:40%}}.prod b{{font-size:14px}}.meta{{display:block;color:var(--mut);font-size:12px;margin-top:2px}}
.cells{{display:flex;flex-direction:column;gap:5px}}
.app{{display:flex;align-items:center;gap:9px;font-size:12.5px}}
.an{{font-weight:700;color:var(--mut);width:30px;font-size:10.5px}}.rs{{font-variant-numeric:tabular-nums;width:74px}}
.pc{{font-weight:700;width:52px;font-variant-numeric:tabular-nums}}.pc.up{{color:var(--up)}}.pc.down{{color:var(--down)}}.pc.flat{{color:var(--flat)}}
.rv{{color:var(--mut);font-size:12px}}
.lvl{{font-size:11px}}
</style>
<div class=wrap>
<h1>UC1 Price Benchmark</h1>
<p class=sub>Every product vs its true like-for-like rival, per platform · built from ALL in-stock listings · Bangalore 560001</p>
<div class=stats>
<div class=stat><b>{tot['prod']}</b><span>products</span></div>
<div class=stat><b>{tot['cmp']}</b><span>comparisons</span></div>
<div class=stat><b>{tot['ex']}</b><span>🟢 exact (same flavour)</span></div>
<div class=stat><b>{tot['cat']}</b><span>🟡 category (flavour varies)</span></div>
<div class=stat><b>{tot['norr']}</b><span>no rival = white space</span></div>
</div>
<div class=note>🟢 <b>exact</b> = same flavour rival (Coke vs Pepsi, trust fully) · 🟡 <b>category</b> = same segment, flavour differs (used only when no flavour-twin) · <b>white space</b> = no rival in our data (a lane you may own). Each comparison is same segment + size + sugar + <b>similar price</b> (rival within 2× on ₹/unit), same app. Click a subcategory to open it.</div>
<div class=filters><b style="align-self:center;font-size:12.5px">Category:</b><button class=on data-c=all>All</button>{catbtns}
 &nbsp; <b style="align-self:center;font-size:12.5px">Match:</b><button class=on data-m=all>All</button><button data-m=exact>🟢 exact</button><button data-m=category>🟡 category</button></div>
{"".join(sections)}
</div>
<script>
let fc='all', fm='all';
function apply(){{
 document.querySelectorAll('section').forEach(s=>{{s.style.display=(fc==='all'||s.dataset.cat===fc)?'':'none';}});
 document.querySelectorAll('tr[data-ml]').forEach(r=>{{r.style.display=(fm==='all'||r.dataset.ml===fm)?'':'none';}});
}}
document.querySelectorAll('.filters button[data-c]').forEach(b=>b.onclick=()=>{{document.querySelectorAll('[data-c]').forEach(x=>x.classList.remove('on'));b.classList.add('on');fc=b.dataset.c;apply();}});
document.querySelectorAll('.filters button[data-m]').forEach(b=>b.onclick=()=>{{document.querySelectorAll('[data-m]').forEach(x=>x.classList.remove('on'));b.classList.add('on');fm=b.dataset.m;apply();}});
</script>"""
open(OUT, "w").write(page)
print(f"wrote {len(page)} bytes -> {OUT}")

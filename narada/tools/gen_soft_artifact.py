#!/usr/bin/env python3
"""Lightweight artifact for the load_all soft-drinks UC1 proof — product → same-app rival, ₹/L + %.
Reads UC1_PRICE_BENCHMARK_ALL_soft-drinks.csv (the load_all output). Observable proof of the coverage unlock."""
import csv, json, os, html

CSV = os.path.join(os.path.dirname(__file__), "..", "..", "narada-intel", "cold-drinks-juices",
                   "UC1_PRICE_BENCHMARK_ALL_soft-drinks.csv")
OUT = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad/soft_uc1.html"
APPS = ("blinkit", "instamart", "zepto")
rows = list(csv.DictReader(open(CSV)))
withriv = [r for r in rows if r.get("n_platforms_compared") not in ("0", "", None)]

def cell(r):
    parts = []
    for a in APPS:
        rs = r.get(f"{a}_rs"); pct = r.get(f"{a}_vs_rivals_pct"); riv = r.get(f"{a}_cheapest_rival", "")
        if not rs: continue
        p = float(pct) if pct not in ("", None) else None
        cls = "flat" if p is None or abs(p) < 3 else ("up" if p > 0 else "down")
        badge = "—" if p is None else (f"+{p:.0f}%" if p > 0 else f"{p:.0f}%")
        parts.append(f'<div class="app"><span class="an">{a[:3].upper()}</span>'
                     f'<span class="rs">₹{rs}/L</span>'
                     f'<span class="pc {cls}">{badge}</span>'
                     f'<span class="rv">{html.escape(riv) if riv else "no rival"}</span></div>')
    return "".join(parts) or '<div class="app"><span class="rv">no in-stock price</span></div>'

# group by segment
segs = {}
for r in withriv:
    segs.setdefault(r["segment"], []).append(r)
seg_order = sorted(segs, key=lambda s: -len(segs[s]))

cards = []
for seg in seg_order:
    items = sorted(segs[seg], key=lambda r: (r["tier"], r["brand"]))
    body = ""
    for r in items:
        ml = r.get("match_level", "")
        badge = (f'<span class="lvl {ml}">{"🟢 exact" if ml=="exact" else "🟡 category"}</span>' if ml else "")
        body += (f'<tr data-tier="{r["tier"]}"><td class="prod"><b>{html.escape(r["brand"])}</b> {badge}'
                 f'<span class="meta">{html.escape(r["flavour"])} · {r["sugar"]} · {r["unit_size"]}ml'
                 f'{"×"+r["pack_count"] if r["pack_count"] not in ("1","") else ""} · <em>{r["tier"]}</em></span></td>'
                 f'<td class="cells">{cell(r)}</td></tr>')
    cards.append(f'<section><h2>{html.escape(seg)} <span class="n">{len(items)}</span></h2>'
                 f'<table>{body}</table></section>')

norr = len(rows) - len(withriv)
page = f"""<title>Soft-drinks UC1 — coverage unlock proof</title>
<style>
:root{{--bg:#faf9f7;--fg:#1a1c1e;--mut:#6b7280;--line:#e6e3de;--card:#fff;--up:#c2410c;--down:#15803d;--flat:#9ca3af;--ac:#0e7490}}
@media(prefers-color-scheme:dark){{:root{{--bg:#14161a;--fg:#e8eaed;--mut:#9aa0a8;--line:#2a2e35;--card:#1b1e23;--up:#fb923c;--down:#4ade80;--flat:#6b7280;--ac:#22d3ee}}}}
:root[data-theme=dark]{{--bg:#14161a;--fg:#e8eaed;--mut:#9aa0a8;--line:#2a2e35;--card:#1b1e23;--up:#fb923c;--down:#4ade80;--flat:#6b7280;--ac:#22d3ee}}
:root[data-theme=light]{{--bg:#faf9f7;--fg:#1a1c1e;--mut:#6b7280;--line:#e6e3de;--card:#fff;--up:#c2410c;--down:#15803d;--flat:#9ca3af;--ac:#0e7490}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}}
.wrap{{max-width:1000px;margin:0 auto;padding:32px 20px 80px}}
h1{{font-size:26px;margin:0 0 4px;letter-spacing:-.02em}}.sub{{color:var(--mut);margin:0 0 24px}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin:0 0 28px}}
.stat{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;flex:1;min-width:150px}}
.stat b{{font-size:24px;display:block;font-variant-numeric:tabular-nums}}.stat span{{color:var(--mut);font-size:13px}}
.note{{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--ac);border-radius:8px;padding:12px 16px;color:var(--mut);font-size:13.5px;margin:0 0 28px}}
section{{margin:0 0 26px}}h2{{font-size:15px;text-transform:capitalize;margin:0 0 8px;display:flex;align-items:center;gap:8px;position:sticky;top:0;background:var(--bg);padding:6px 0}}
h2 .n{{background:var(--ac);color:#fff;border-radius:20px;font-size:11px;padding:1px 9px;font-weight:600}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}}
td{{padding:11px 14px;border-top:1px solid var(--line);vertical-align:top}}tr:first-child td{{border-top:0}}
.prod{{width:38%}}.prod b{{font-size:14.5px}}.meta{{display:block;color:var(--mut);font-size:12.5px;margin-top:2px}}.meta em{{color:var(--ac);font-style:normal;font-weight:600}}
.cells{{display:flex;flex-direction:column;gap:6px}}
.app{{display:flex;align-items:center;gap:10px;font-size:13px}}
.an{{font-weight:700;color:var(--mut);width:32px;font-size:11px}}.rs{{font-variant-numeric:tabular-nums;width:70px}}
.pc{{font-weight:700;width:56px;font-variant-numeric:tabular-nums}}.pc.up{{color:var(--up)}}.pc.down{{color:var(--down)}}.pc.flat{{color:var(--flat)}}
.rv{{color:var(--mut);font-size:12.5px}}
.lvl{{font-size:10.5px;font-weight:700;padding:1px 7px;border-radius:20px;vertical-align:middle}}
.lvl.exact{{background:rgba(21,128,61,.14);color:var(--down)}}.lvl.category{{background:rgba(194,65,12,.14);color:var(--up)}}
.filters{{display:flex;gap:8px;margin:0 0 20px}}.filters button{{background:var(--card);border:1px solid var(--line);color:var(--fg);border-radius:20px;padding:6px 14px;cursor:pointer;font-size:13px}}
.filters button.on{{background:var(--ac);color:#fff;border-color:var(--ac)}}
</style>
<div class="wrap">
<h1>Soft-drinks price benchmark</h1>
<p class="sub">The coverage unlock — built from <b>all in-stock listings</b> (load_all), not just cross-app matches · Bangalore 560001</p>
<div class="stats">
<div class="stat"><b>{len(rows)}</b><span>distinct products</span></div>
<div class="stat"><b>{len(withriv)}</b><span>with a real rival</span></div>
<div class="stat"><b>{norr}</b><span>no rival in our data</span></div>
<div class="stat"><b>{len(seg_order)}</b><span>genuine segments</span></div>
</div>
<div class="note">Each comparison is same <b>segment + tier + sugar + size</b>, same app (Blinkit-vs-Blinkit). Every row carries a <b>match level</b>: <span class="lvl exact">🟢 exact</span> = same flavour (Coke vs Pepsi, tightest) · <span class="lvl category">🟡 category</span> = same segment+tier, flavour differs (used only when no flavour-twin exists, e.g. kombucha masala vs pineapple). QA-verified (AI+web, 3 rounds) — caught &amp; fixed Jameson (whiskey), Borécha (kombucha), cross-flavour mixes. Many colas sit at <b>0%</b> because Coke/Thums Up/Pepsi price-match at ₹52/L — a real finding. Coverage is Blinkit-heavy (thin Instamart/Zepto overlap = data limit, not error).</div>
<div class="filters"><button class="on" data-t="all">All tiers</button><button data-t="mass">Mass</button><button data-t="premium">Premium</button></div>
{"".join(cards)}
</div>
<script>
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('.filters button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
 const t=b.dataset.t;document.querySelectorAll('tr').forEach(r=>{{r.style.display=(t==='all'||r.dataset.tier===t)?'':'none';}});
 document.querySelectorAll('section').forEach(s=>{{const any=[...s.querySelectorAll('tr')].some(r=>r.style.display!=='none');s.style.display=any?'':'none';}});
}});
</script>"""
open(OUT, "w").write(page)
print(f"wrote {len(page)} bytes -> {OUT}")

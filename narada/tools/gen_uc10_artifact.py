#!/usr/bin/env python3
"""UC10 white-space browser: pick a brand → see its expansion gaps (flavour/platform/size) vs same-tier rivals.
Reads every UC10_WHITESPACE.csv. The 'ready-made list of where to expand next' (Yash), per brand."""
import csv, glob, os, json, html

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
OUT = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad/uc10.html"
data = []
for f in sorted(glob.glob(os.path.join(ROOT, "narada-intel", "*", "UC10_WHITESPACE.csv"))):
    cat = os.path.basename(os.path.dirname(f))
    for r in csv.DictReader(open(f)):
        data.append({"cat": cat, "brand": r["brand"], "sub": r["subcategory"], "type": r["type"].lower().replace(" ", "-"),
                     "missing": r["opportunity"], "n": int(r["rival_count"]), "rivals": r["rivals_who_have_it"],
                     "strong": r["priority"] == "STRONG"})
brands = sorted({d["brand"] for d in data}, key=lambda b: (-sum(1 for d in data if d["brand"] == b), b))
J = json.dumps(data)
BJ = json.dumps(brands)
page = f"""<title>UC10 — White-space / expansion gaps</title>
<style>
:root{{--bg:#faf9f7;--fg:#1a1c1e;--mut:#6b7280;--line:#e6e3de;--card:#fff;--ac:#7c3aed;--fl:#0e7490;--pl:#b45309;--sz:#15803d}}
@media(prefers-color-scheme:dark){{:root{{--bg:#141018;--fg:#e8eaed;--mut:#9aa0a8;--line:#2c2836;--card:#1c1826;--ac:#a78bfa;--fl:#22d3ee;--pl:#fbbf24;--sz:#4ade80}}}}
:root[data-theme=dark]{{--bg:#141018;--fg:#e8eaed;--mut:#9aa0a8;--line:#2c2836;--card:#1c1826;--ac:#a78bfa;--fl:#22d3ee;--pl:#fbbf24;--sz:#4ade80}}
:root[data-theme=light]{{--bg:#faf9f7;--fg:#1a1c1e;--mut:#6b7280;--line:#e6e3de;--card:#fff;--ac:#7c3aed;--fl:#0e7490;--pl:#b45309;--sz:#15803d}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}}
.wrap{{max-width:940px;margin:0 auto;padding:30px 18px 80px}}
h1{{font-size:25px;margin:0 0 4px}}.sub{{color:var(--mut);margin:0 0 22px}}
.pick{{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 18px}}
select{{background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:9px;padding:9px 13px;font-size:15px;font-weight:600;min-width:220px}}
.note{{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--ac);border-radius:8px;padding:11px 15px;color:var(--mut);font-size:13px;margin:0 0 20px}}
h2{{font-size:14px;text-transform:capitalize;margin:18px 0 8px;color:var(--mut)}}
.gap{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 15px;margin:0 0 8px;display:flex;gap:12px;align-items:flex-start}}
.tag{{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.03em;padding:3px 9px;border-radius:6px;white-space:nowrap;margin-top:1px}}
.tag.flavour{{background:color-mix(in srgb,var(--fl) 16%,transparent);color:var(--fl)}}
.tag.platform{{background:color-mix(in srgb,var(--pl) 16%,transparent);color:var(--pl)}}
.tag.size{{background:color-mix(in srgb,var(--sz) 16%,transparent);color:var(--sz)}}
.tag.price-band{{background:color-mix(in srgb,var(--ac) 18%,transparent);color:var(--ac)}}
.tag.claim{{background:color-mix(in srgb,#9333ea 20%,transparent);color:#a855f7}}
.gbody b{{font-size:14.5px}}.gbody .r{{display:block;color:var(--mut);font-size:12.5px;margin-top:2px}}
.strong{{color:var(--ac);font-weight:700;font-size:11px}}
.empty{{color:var(--mut);padding:20px;text-align:center}}
.stat{{color:var(--mut);font-size:13px;margin:0 0 10px}}
</style>
<div class=wrap>
<h1>UC10 — White-space &amp; Expansion Gaps</h1>
<p class=sub>For a brand: which flavours, platforms &amp; sizes rivals cover that you don't · the "where to expand next" list · Bangalore 560001</p>
<div class=pick><b>Brand:</b><select id=b></select><span class=stat id=cnt></span></div>
<div class=note>Each gap = a same-tier rival sells something <b>you don't</b>. <span class="tag flavour">flavour</span> a variant you're missing · <span class="tag platform">platform</span> an app you're not on · <span class="tag size">size</span> a pack size you don't offer · <span class="tag price-band">price-band</span> a price band (premium/entry) rivals cover, you don't · <span class="tag claim">claim</span> a functional claim (no-added-sugar/high-protein…) rivals have, you don't. <span class=strong>STRONG</span> = ≥3 rivals fill it. HONESTY: "missing in OUR data" = an opportunity to verify, not a proven market absence.</div>
<div id=out></div>
</div>
<script>
const DATA={J}, BRANDS={BJ};
const sel=document.getElementById('b');
BRANDS.forEach(b=>{{const n=DATA.filter(d=>d.brand===b).length;const o=document.createElement('option');o.value=b;o.textContent=b+' ('+n+' gaps)';sel.appendChild(o);}});
function render(){{
 const b=sel.value; const rows=DATA.filter(d=>d.brand===b);
 document.getElementById('cnt').textContent=rows.length+' gaps across '+new Set(rows.map(r=>r.sub)).size+' subcategories';
 const bySub={{}}; rows.forEach(r=>{{(bySub[r.sub]=bySub[r.sub]||[]).push(r);}});
 let h='';
 Object.keys(bySub).sort().forEach(sub=>{{
   h+='<h2>'+sub+'</h2>';
   bySub[sub].sort((a,c)=>c.n-a.n).forEach(r=>{{
     h+='<div class=gap><span class="tag '+r.type+'">'+r.type+'</span><div class=gbody><b>'+r.missing+'</b>'
       +(r.strong?' <span class=strong>STRONG</span>':'')
       +'<span class=r>rivals who have it: '+r.rivals+'</span></div></div>';
   }});
 }});
 document.getElementById('out').innerHTML=h||'<div class=empty>No gaps — this brand covers everything its rivals do. 🎉</div>';
}}
sel.onchange=render;
// default to Coca-Cola if present, else first brand
sel.value=BRANDS.includes('Coca-Cola')?'Coca-Cola':BRANDS[0]; render();
</script>"""
open(OUT, "w").write(page)
print(f"wrote {len(page)} bytes ({len(data)} gaps, {len(brands)} brands) -> {OUT}")

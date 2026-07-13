#!/usr/bin/env python3
"""
Garuda · Human Review PAGE (visual, pattern-capturing).
Each held item: BIG zoomable product photos + all available data (name/brand/size/price/
stock/link per platform) + SAME/DIFFERENT + a COMPULSORY comment (the human's reasoning —
this becomes the matching PATTERN the vision AI learns from). "Download decisions" exports
master_id, decision, comment → hand back to certify + grow the rubric.

Run: python3 garuda/src/make_review_page.py   Out: garuda-intel/HUMAN_REVIEW.html
"""
import os, csv, json, html
import subcategories as SC

SRC = os.path.join(SC.ROOT, "garuda-intel", "HUMAN_REVIEW.csv")
rows = list(csv.DictReader(open(SRC))) if os.path.exists(SRC) else []
PLATS = ["blinkit", "instamart", "zepto"]
PBADGE = {"1": ("#c62828", "P1 · price-gap"), "2": ("#ef6c00", "P2 · unsure"), "3": ("#607d8b", "P3 · likely-diff")}

# per-subcat master lookup (for full per-platform name/price)
MASTERS = {}
for sub in SC.CONFIG:
    mp = os.path.join(SC.out_dir(sub), "mapped.json")
    if os.path.exists(mp):
        MASTERS[sub] = {m["master_id"]: m for m in json.load(open(mp))}

def cell(r, sub, mid, p):
    img = r.get(f"{p}_img", ""); link = r.get(f"{p}_link", ""); val = r.get(p, "")
    m = MASTERS.get(sub, {}).get(mid, {})
    e = (m.get("matches") or {}).get(p)
    name = html.escape((e or {}).get("name") or "")
    if img:
        media = (f'<img class="zoom" src="{html.escape(img)}" onclick="lb(this.src)" title="click to zoom">')
    else:
        media = f'<div class="stat">{html.escape(val) or "—"}</div>'
    op = f'<a class="open" href="{html.escape(link)}" target="_blank" rel="noopener">🔗 open page ↗</a>' if link else ""
    nm = f'<div class="nm">{name}</div>' if name else ""
    pv = f'<div class="pr">{html.escape(str(val))}</div>' if val else ""
    return f'<td><div class="ph">{p.title()}</div>{media}{nm}{pv}{op}</td>'

cards = []
for r in rows:
    pr = r["priority"]; col, badge = PBADGE.get(pr, ("#607d8b", "P?"))
    sub = r["subcategory"]; mid = r["master_id"]
    m = MASTERS.get(sub, {}).get(mid, {})
    meta = f'brand: <b>{html.escape(m.get("brand") or "?")}</b> · size: <b>{m.get("qty_ml_or_g","?")}ml ×{m.get("pack_count","?")}</b> · variant: <b>{html.escape(m.get("variant") or "regular")}</b>'
    tds = "".join(cell(r, sub, mid, p) for p in PLATS)
    cards.append(f'''
    <div class="card" data-pr="{pr}" data-id="{mid}">
      <div class="head">
        <span class="badge" style="background:{col}">{badge}</span>
        <span class="prod">{html.escape(r["product"])}</span>
        <span class="sub">{sub}</span>
      </div>
      <div class="meta">{meta} &nbsp;·&nbsp; <span class="ask">{html.escape(r["what_to_check"])}</span></div>
      <table><tr>{tds}</tr></table>
      <div class="dec">
        <button class="b same" onclick="mark('{mid}','SAME',this)">✅ SAME</button>
        <button class="b diff" onclick="mark('{mid}','DIFFERENT',this)">❌ DIFFERENT</button>
        <input class="cmt" id="c_{mid}" placeholder="Why? (required) e.g. same can, colour+flavour match / different flavour graphic"
               oninput="upd()">
        <span class="picked" id="p_{mid}"></span>
      </div>
    </div>''')

page = f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Garuda · Human Review</title>
<style>
 body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f5f7;color:#12123a;margin:0}}
 header{{background:#12123a;color:#fff;padding:16px 22px;position:sticky;top:0;z-index:20}}
 header h1{{margin:0 0 4px;font-size:19px}} header p{{margin:0;opacity:.85;font-size:13px}}
 .bar{{background:#fff6d8;padding:8px 22px;font-size:13px;position:sticky;top:58px;z-index:19;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
 .bar button{{padding:6px 12px;border:0;border-radius:6px;background:#12123a;color:#fff;cursor:pointer;font-size:13px}}
 .filt{{cursor:pointer;padding:4px 10px;border-radius:20px;background:#eee;font-size:12px}}
 .wrap{{max-width:1080px;margin:0 auto;padding:16px}}
 .card{{background:#fff;border-radius:10px;margin:16px 0;padding:12px 14px;box-shadow:0 1px 4px rgba(0,0,0,.08)}}
 .head{{display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
 .badge{{color:#fff;font-size:11px;font-weight:700;padding:3px 8px;border-radius:20px}}
 .prod{{font-weight:700;font-size:15px}} .sub{{font-size:11px;color:#888}}
 .meta{{font-size:12px;color:#555;margin:6px 0 8px}} .ask{{color:#a06010}}
 table{{width:100%;border-collapse:collapse;table-layout:fixed}}
 td{{width:33.3%;text-align:center;vertical-align:top;padding:8px;border-right:1px solid #f0f0f0}}
 .ph{{font-size:11px;color:#666;margin-bottom:6px;font-weight:600}}
 img.zoom{{max-height:240px;max-width:100%;object-fit:contain;cursor:zoom-in;border-radius:6px;background:#fafafa}}
 .nm{{font-size:12px;margin-top:6px;line-height:1.3;color:#333}} .pr{{font-weight:700;margin-top:3px;font-size:14px}}
 .stat{{color:#bbb;font-size:12px;padding-top:80px}}
 .open{{display:inline-block;margin-top:6px;font-size:12px;font-weight:600;color:#fff;background:#2b6cb0;padding:5px 10px;border-radius:6px;text-decoration:none}}
 .dec{{margin-top:10px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
 .b{{padding:8px 16px;border:2px solid #ddd;border-radius:8px;background:#fff;cursor:pointer;font-size:14px;font-weight:600}}
 .b.same.on{{border-color:#25a55f;background:#e3f6ec;color:#1a7d47}} .b.diff.on{{border-color:#e0443e;background:#fde8e7;color:#b32720}}
 .cmt{{flex:1;min-width:280px;padding:8px 10px;border:2px solid #e0a050;border-radius:8px;font-size:13px}}
 .picked{{font-size:12px;color:#666}}
 /* lightbox */
 #lb{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.9);z-index:100;justify-content:center;align-items:center}}
 #lb img{{max-height:90vh;max-width:92vw;transition:transform .1s;cursor:grab}}
 #lbc{{position:fixed;top:16px;right:24px;color:#fff;font-size:34px;cursor:pointer}}
 #lbh{{position:fixed;bottom:16px;color:#fff;font-size:13px;opacity:.8}}
</style></head><body>
<header><h1>🧑‍⚖️ Garuda · Human Review — teach the pattern</h1>
 <p>{len(rows)} items. Look at the photos → SAME / DIFFERENT → <b>write WHY (required)</b>. Your reasons become the AI's patterns.</p></header>
<div class="bar">
  <button onclick="download_()">⬇️ Download my decisions</button>
  <span id="count">0 decided</span>
  <span style="margin-left:auto">show:</span>
  <span class="filt" onclick="filt('all')">all</span>
  <span class="filt" onclick="filt('1')">P1 price-gap</span>
  <span class="filt" onclick="filt('2')">P2 unsure</span>
  <span class="filt" onclick="filt('3')">P3 likely-diff</span>
</div>
<div class="wrap">{''.join(cards)}</div>
<div id="lb" onclick="if(event.target.id==='lb')closeLb()">
  <span id="lbc" onclick="closeLb()">✕</span><img id="lbimg" src=""><div id="lbh">scroll to zoom · click outside to close</div>
</div>
<script>
 // auto-save to browser → your work is never lost (survives close/refresh)
 const D=JSON.parse(localStorage.getItem('garuda_D')||'{{}}');
 const C=JSON.parse(localStorage.getItem('garuda_C')||'{{}}');
 function save(){{localStorage.setItem('garuda_D',JSON.stringify(D)); localStorage.setItem('garuda_C',JSON.stringify(C));}}
 function mark(id,v,btn){{
   D[id]=v; const card=btn.closest('.card');
   card.querySelectorAll('.b').forEach(b=>b.classList.remove('on')); btn.classList.add('on');
   document.getElementById('p_'+id).textContent='→ '+v; save(); upd();
 }}
 function upd(){{
   let n=0; document.querySelectorAll('.card').forEach(c=>{{
     const id=c.dataset.id; C[id]=document.getElementById('c_'+id).value.trim();
     if(D[id]) n++;
   }});
   save(); document.getElementById('count').textContent=n+' decided';
 }}
 // on load: restore previous choices
 window.addEventListener('load',()=>{{
   document.querySelectorAll('.card').forEach(c=>{{
     const id=c.dataset.id;
     if(C[id]) document.getElementById('c_'+id).value=C[id];
     if(D[id]){{
       const cls=D[id]==='SAME'?'.same':'.diff';
       const b=c.querySelector('.b'+cls); if(b) b.classList.add('on');
       document.getElementById('p_'+id).textContent='→ '+D[id];
     }}
   }});
   upd();
 }});
 function filt(p){{document.querySelectorAll('.card').forEach(c=>c.style.display=(p==='all'||c.dataset.pr===p)?'':'none');}}
 function download_(){{
   const missing=[];
   for(const id in D){{ if(!C[id]||!C[id].trim()) missing.push(id); }}
   if(missing.length){{ alert('Please add a WHY-comment for every decided item ('+missing.length+' missing). The comment is how the AI learns the pattern.'); return; }}
   let csv='master_id,human_decision,comment\\n';
   for(const id in D){{ csv+=id+','+D[id]+',"'+(C[id]||'').replace(/"/g,'\\'\\'')+'"\\n'; }}
   const a=document.createElement('a'); a.href='data:text/csv;charset=utf-8,'+encodeURIComponent(csv);
   a.download='my_review_decisions.csv'; a.click();
 }}
 // lightbox zoom
 let z=1;
 function lb(src){{z=1; const i=document.getElementById('lbimg'); i.src=src; i.style.transform='scale(1)'; document.getElementById('lb').style.display='flex';}}
 function closeLb(){{document.getElementById('lb').style.display='none';}}
 document.getElementById('lb').addEventListener('wheel',e=>{{e.preventDefault(); z=Math.min(6,Math.max(1,z+(e.deltaY<0?0.2:-0.2))); document.getElementById('lbimg').style.transform='scale('+z+')';}},{{passive:false}});
</script></body></html>'''

path = os.path.join(SC.ROOT, "garuda-intel", "HUMAN_REVIEW.html")
open(path, "w").write(page)
print(f"wrote {os.path.relpath(path, SC.ROOT)}  ({len(rows)} items · big zoom images · required comments)")

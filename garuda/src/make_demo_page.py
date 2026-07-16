#!/usr/bin/env python3
"""
Garuda · CEO DEMO page — one clean, filterable product explorer across ALL categories.
Filters: category → subcategory → bucket (matched / unsure / other-held / single) + search.
Rich cards: image · name · brand · size · price · MRP · per-app · link · reason.
Singles are SAMPLED (~SAMPLE per subcat) so the page stays clean (not all 8,000 listings).
Output: garuda-intel/GARUDA_DEMO.html   ·   Run: python3 make_demo_page.py
"""
import json, os, html
import subcategories as SC
SNAPSHOT_DATE = SC.SNAPSHOT.split("@")[-1] if "@" in SC.SNAPSHOT else SC.SNAPSHOT

APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
import csv as _csv
def _db_matched():   # authoritative deduped-product count from the master DB
    p = os.path.join(SC.ROOT, "garuda-db", "data", "listings.csv")
    if not os.path.exists(p):
        return None
    return len({r["cly_id"] for r in _csv.DictReader(open(p)) if r["status"] == "matched"})
DB_MATCHED = _db_matched()

def esc(x): return html.escape(str(x if x is not None else "—"))
def load(p): return json.load(open(p)) if os.path.exists(p) else []

def img_url(p, ref):
    if not ref: return ""
    ref = str(ref)
    if p == "blinkit":   return ref if ref.startswith("http") else ""
    if p == "instamart": return ref if ref.startswith("http") else "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""
def link(p, sid):
    sid = str(sid)
    return {"blinkit": f"https://blinkit.com/prn/x/prid/{sid}",
            "instamart": f"https://www.swiggy.com/instamart/item/{sid}",
            "zepto": f"https://www.zeptonow.com/pn/x/pvid/{sid}"}.get(p, "")

def appcol(p, r):
    src = img_url(p, r.get("image_url"))
    img = (f'<img src="{esc(src)}" loading="lazy" onerror="this.replaceWith(Object.assign(document.createElement(\'div\'),{{className:\'noimg\',textContent:\'no image\'}}))">'
           if src else '<div class="noimg">no image</div>')
    url = link(p, r.get("source_id"))
    a = f'<a class="open" href="{esc(url)}" target="_blank" rel="noopener">open ↗</a>' if url else ""
    size = r.get("pack_text") or (f'{r.get("net_weight_g")} g' if r.get("net_weight_g") else None)
    mrp = f' · <span class="strike">MRP ₹{esc(r.get("mrp"))}</span>' if r.get("mrp") else ""
    return f'''<div class="col"><span class="app {p}">{p}</span>{img}
      <div class="nm">{esc(r.get("name",""))}</div>
      <div class="mt">⚖ {esc(size)}</div>
      <div class="pr">₹{esc(r.get("price"))}{mrp}</div>{a}</div>'''

def card(cat, sub, bucket, cols_html, reason_html, names, top_html="", apps=()):
    cls = {"matched": "b-matched", "unsure": "b-unsure", "other": "b-other", "single": "b-single"}[bucket]
    ap = sorted(set(apps))
    return (f'<div class="card {cls}" data-cat="{esc(cat)}" data-sub="{esc(sub)}" data-bucket="{bucket}" '
            f'data-apps="{" ".join(ap)}" data-napps="{len(ap)}" '
            f'data-q="{esc(names.lower())}">{top_html}<div class="apps">{cols_html}</div>{reason_html}</div>')

cards = []
counts = {b: 0 for b in ("matched", "unsure", "other", "single")}
subcats_by_cat = {c: [] for c in cats}

for cat in cats:
    for sub in sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat):
        d = SC.out_dir(sub)
        idx = {}
        for a in APPS:
            for r in load(os.path.join(d, f"{a}_clean.json")): idx[(a, str(r["source_id"]))] = r
        if not idx: continue
        subcats_by_cat[cat].append(sub)
        shown_sets = load(os.path.join(d, "_shown_groups.json"))
        shown_items = set()
        masters = load(os.path.join(d, "mapped.json"))
        # master lookup: (platform, source_id) -> (master_id, display_name)  — for the matched-card header
        mid = {}
        for m in masters:
            info = (m.get("master_id", ""), m.get("display_name", ""))
            for p, e in m["matches"].items():
                mid[(p, str(e["source_id"]))] = info
            for e in m.get("extras", []):
                mid[(e["platform"], str(e["source_id"]))] = info

        # 1) MATCHED — from _shown_groups (with master name + Clymin ID)
        for g in shown_sets:
            recs = [(p, idx.get((p, str(sid)))) for p, sid in g]
            recs = [(p, r) for p, r in recs if r]
            for p, sid in g: shown_items.add((p, str(sid)))
            if not recs: continue
            master_id, master_nm = next((mid.get((p, str(sid))) for p, sid in g if mid.get((p, str(sid)))), ("", ""))
            top = f'<div class="master">🆔 <b>{esc(master_id)}</b> · {esc(master_nm)}</div>' if master_id else ""
            cols = "".join(appcol(p, r) for p, r in recs)
            names = " ".join(r.get("name", "") for _, r in recs) + f" {master_nm} {master_id}"
            brands = {(r.get("brand") or "").strip().lower() for _, r in recs if r.get("brand")}
            reason = (f'<div class="rz rz-ok">✅ <b>Same product</b> — matched across '
                      f'{len(recs)} apps{(" · brand " + esc(list(brands)[0])) if len(brands)==1 else ""} · '
                      f'2-pass AI judgment (Claude · prototype) · snapshot {esc(SNAPSHOT_DATE)}</div>')
            cards.append(card(cat, sub, "matched", cols, reason, names, top_html=top, apps=[p for p,_ in recs])); counts["matched"] += 1

        # 2) UNSURE (price-gap) & 3) OTHER-HELD — from cross-app masters not shown
        for m in masters:
            if m.get("n_platforms", 0) < 2: continue
            items = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
            if all(it in shown_items for it in items): continue     # already matched
            recs = [(p, idx.get((p, sid))) for p, sid in items]
            recs = [(p, r) for p, r in recs if r]
            if len(recs) < 2: continue
            cols = "".join(appcol(p, r) for p, r in recs)
            names = " ".join(r.get("name", "") for _, r in recs)
            if "prices disagree" in (m.get("flag_reason") or ""):
                pr = [r.get("price") for _, r in recs if r.get("price")]
                gap = f" — {round((max(pr)/min(pr)-1)*100)}% gap (₹{min(pr)} vs ₹{max(pr)})" if len(pr) >= 2 and min(pr) else ""
                reason = (f'<div class="rz rz-unsure">⚠️ <b>Unsure — held</b>: prices disagree across apps{gap}. '
                          f'Held for a human to confirm it\'s the same item (not a size/promo/wrong-match).</div>')
                cards.append(card(cat, sub, "unsure", cols, reason, names, apps=[p for p,_ in recs])); counts["unsure"] += 1
            else:
                reason = (f'<div class="rz rz-other">🔶 <b>Held — likely different products</b>: the rule grouped these '
                          f'(same brand + size) but the AI judge flagged them as a probable mismatch '
                          f'(e.g. different flavour/edition). Not shown as a match.</div>')
                cards.append(card(cat, sub, "other", cols, reason, names, apps=[p for p,_ in recs])); counts["other"] += 1

        # 4) SINGLE — sample of listings NOT in any pair
        paired = shown_items | {(p, str(e["source_id"])) for m in masters if m.get("n_platforms", 0) >= 2
                                for p, e in m["matches"].items()}
        singles = [(p, sid, r) for (p, sid), r in idx.items() if (p, sid) not in paired]
        singles.sort(key=lambda x: (x[0], x[1]))
        for p, sid, r in singles:
            cols = appcol(p, r)
            reason = f'<div class="rz rz-single">· <b>Single</b> — listed on <b>{p}</b> only (no cross-app twin to match)</div>'
            cards.append(card(cat, sub, "single", cols, reason, r.get("name", ""), apps=[p])); counts["single"] += 1

OUT = os.path.join(SC.ROOT, "garuda-intel", "GARUDA_DEMO.html")
sc_json = json.dumps({c: subcats_by_cat[c] for c in cats})
tot_single_all = 6543
page = f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Garuda — Product Explorer (CEO Demo)</title>
<style>
 :root{{--ink:#0f172a;--soft:#64748b;--line:#e2e8f0;--bg:#f1f5f9;--ok:#16a34a;--unsure:#d97706;--other:#ea580c;--single:#64748b}}
 *{{box-sizing:border-box}} body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;background:var(--bg);color:var(--ink)}}
 header{{background:#0f172a;color:#fff;padding:18px 24px}}
 header h1{{margin:0;font-size:20px;font-weight:800;letter-spacing:-.01em}}
 header .sub{{color:#93c5fd;font-size:13px;margin-top:3px}}
 .stats{{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}}
 .stat{{background:#1e293b;border-radius:8px;padding:6px 12px;font-size:12.5px}} .stat b{{font-size:15px}}
 .bar{{position:sticky;top:0;z-index:9;background:#fff;border-bottom:1px solid var(--line);padding:12px 24px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
 select,input{{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff}}
 input{{flex:1;min-width:160px}}
 .tabs{{display:flex;gap:6px;flex-wrap:wrap}}
 .tab{{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 13px;font-size:13px;cursor:pointer;color:var(--soft)}}
 .tab.on{{background:#0f172a;color:#fff;border-color:#0f172a}}
 .count{{color:var(--soft);font-size:13px;margin-left:auto}}
 .grid{{padding:18px 24px;display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px}}
 .card{{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px;box-shadow:0 1px 2px #0000000d}}
 .card.b-matched{{border-left:4px solid var(--ok)}} .card.b-unsure{{border-left:4px solid var(--unsure)}}
 .card.b-other{{border-left:4px solid var(--other)}} .card.b-single{{border-left:4px solid var(--single)}}
 .apps{{display:flex;gap:10px;flex-wrap:wrap}}
 .col{{flex:1;min-width:120px;border:1px solid var(--line);border-radius:9px;padding:8px;background:#fafafa}}
 .col img{{width:100%;height:96px;object-fit:contain;background:#fff;border-radius:7px;display:block;margin-bottom:6px}}
 .noimg{{height:96px;display:flex;align-items:center;justify-content:center;color:#cbd5e1;font-size:11px;background:#fff;border-radius:7px;margin-bottom:6px}}
 .app{{display:inline-block;font-size:10px;font-weight:700;color:#fff;padding:2px 7px;border-radius:5px;margin-bottom:5px;text-transform:capitalize}}
 .blinkit{{background:#f8cd1c;color:#333}} .instamart{{background:#fc8019}} .zepto{{background:#4b1e9e}}
 .master{{font-size:12px;color:#0f172a;background:#eef2ff;border:1px solid #e0e7ff;border-radius:7px;padding:5px 9px;margin-bottom:9px}} .master b{{font-family:ui-monospace,Menlo,monospace;color:#4338ca}}
 .nm{{font-size:12.5px;font-weight:600;line-height:1.3;min-height:32px}}
 .mt{{font-size:11.5px;color:var(--soft);margin-top:3px}} .pr{{font-size:13px;font-weight:700;margin-top:3px}}
 .strike{{color:var(--soft);font-weight:400;text-decoration:line-through;font-size:11px}}
 .open{{display:inline-block;margin-top:5px;font-size:11.5px;color:#2563eb;text-decoration:none}}
 .rz{{margin-top:10px;padding:8px 10px;border-radius:8px;font-size:12.5px;line-height:1.4}}
 .rz-ok{{background:#f0fdf4;color:#166534}} .rz-unsure{{background:#fffbeb;color:#92400e}}
 .rz-other{{background:#fff7ed;color:#9a3412}} .rz-single{{background:#f8fafc;color:#475569}}
 .empty{{padding:40px;text-align:center;color:var(--soft)}}
</style></head><body>
<header>
 <h1>🦅 Garuda — Product Explorer</h1>
 <div class="sub">Same product resolved across Blinkit · Instamart · Zepto · Bangalore 560001 · snapshot 2026-06-29</div>
 <div class="stats">
   <span class="stat">🟢 Matched <b>{DB_MATCHED}</b> <small style="opacity:.7">products · {counts['matched']} cards</small></span>
   <span class="stat">🟡 Unsure <b>{counts['unsure']}</b></span>
   <span class="stat">🟠 Other-held <b>{counts['other']}</b></span>
   <span class="stat">⚪ Single <b>{counts['single']}</b></span>
 </div>
</header>
<div class="bar">
 <select id="cat"><option value="">All categories</option>{"".join(f'<option>{esc(c)}</option>' for c in cats)}</select>
 <select id="sub"><option value="">All subcategories</option></select>
 <select id="plat"><option value="">All platforms</option><option value="blinkit">Blinkit</option><option value="instamart">Instamart</option><option value="zepto">Zepto</option></select>
 <select id="napps"><option value="">Any coverage</option><option value="3">On all 3 apps</option><option value="2">On 2 apps</option><option value="1">Single (1 app)</option></select>
 <div class="tabs" id="tabs">
   <span class="tab on" data-b="">All</span><span class="tab" data-b="matched">Matched</span>
   <span class="tab" data-b="unsure">Unsure</span><span class="tab" data-b="other">Other-held</span>
   <span class="tab" data-b="single">Single</span>
 </div>
 <input id="q" placeholder="search product / brand…">
 <span class="count" id="count"></span>
</div>
<div class="grid" id="grid">{"".join(cards)}</div>
<div class="empty" id="empty" style="display:none">No products match these filters.</div>
<script>
 const SUBS={sc_json};
 const catSel=document.getElementById('cat'),subSel=document.getElementById('sub'),q=document.getElementById('q');
 const platSel=document.getElementById('plat'),nSel=document.getElementById('napps');
 const cardsEl=[...document.querySelectorAll('.card')]; let bucket='';
 function fillSubs(){{const c=catSel.value;const list=c?(SUBS[c]||[]):[...new Set(Object.values(SUBS).flat())];subSel.innerHTML='<option value="">All subcategories</option>'+list.map(s=>`<option>${{s}}</option>`).join('');}}
 catSel.onchange=()=>{{fillSubs();filter();}};
 subSel.onchange=filter; q.oninput=filter; platSel.onchange=filter; nSel.onchange=filter;
 document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));t.classList.add('on');bucket=t.dataset.b;filter();}});
 function filter(){{const c=catSel.value,s=subSel.value,term=q.value.trim().toLowerCase(),plat=platSel.value,na=nSel.value;let n=0;
   cardsEl.forEach(el=>{{const ok=(!c||el.dataset.cat===c)&&(!s||el.dataset.sub===s)&&(!bucket||el.dataset.bucket===bucket)&&(!plat||el.dataset.apps.split(' ').includes(plat))&&(!na||el.dataset.napps===na)&&(!term||el.dataset.q.includes(term));el.style.display=ok?'':'none';if(ok)n++;}});
   document.getElementById('count').textContent=n+' shown';document.getElementById('empty').style.display=n?'none':'';}}
 fillSubs(); filter();
</script></body></html>'''
open(OUT, "w").write(page)
print(f"GARUDA_DEMO.html → matched {counts['matched']} · unsure {counts['unsure']} · other-held {counts['other']} · single {counts['single']} (ALL products)")
print(f"→ {os.path.relpath(OUT, SC.ROOT)}")

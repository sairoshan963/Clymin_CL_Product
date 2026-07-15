#!/usr/bin/env python3
"""
Garuda · HELD-RESOLUTION viewer — SHOWS how the double-verify decided each held pair (read-only, changes no data).
Rebuilds the 104 held pairs (unsure/price-gap + other-held) in the SAME deterministic order the judges saw,
joins the two judge verdicts (neutral + skeptic), and renders each pair as a card with:
  · the products side-by-side (image / name / size / price per app)
  · Judge A (neutral) verdict + reason  ·  Judge B (skeptic) verdict + reason
  · the OUTCOME:  recover→match (both SAME) · split→single (both DIFFERENT) · hold (judges disagree/unsure)
Filterable by outcome · bucket · category · search.  Output: garuda-intel/HELD_RESOLUTION.html
Run: python3 make_held_resolution_page.py
"""
import json, os, html
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")
S = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad"
NEUTRAL = json.load(open(os.path.join(S, "held_judge_neutral.json")))
SKEPTIC = json.load(open(os.path.join(S, "held_judge_skeptic.json")))
VISION = json.load(open(os.path.join(S, "held_judge_vision.json"))) if os.path.exists(os.path.join(S, "held_judge_vision.json")) else {}
GOLD_PULLED = {"8": "gold set: Red Bull 6-pack vs 12-pack — different pack count"}   # FP the human key caught

def esc(x): return html.escape(str(x if x is not None else "—"))
def load(p): return json.load(open(p)) if os.path.exists(p) else []
def img_url(p, ref):
    if not ref: return ""
    ref = str(ref)
    if p == "blinkit":   return ref if ref.startswith("http") else ""
    if p == "instamart": return ref if ref.startswith("http") else "https://media-assets.swiggy.com/swiggy/image/upload/" + ref
    if p == "zepto":     return ref if ref.startswith("http") else "https://cdn.zeptonow.com/production/" + ref
    return ""
def appcol(p, r):
    src = img_url(p, r.get("image_url"))
    img = (f'<img src="{esc(src)}" loading="lazy" onerror="this.replaceWith(Object.assign(document.createElement(\'div\'),{{className:\'noimg\',textContent:\'no image\'}}))">'
           if src else '<div class="noimg">no image</div>')
    size = r.get("pack_text") or (f'{r.get("net_weight_g")} g' if r.get("net_weight_g") else None)
    return f'''<div class="col"><span class="app {p}">{p}</span>{img}
      <div class="nm">{esc(r.get("name",""))}</div><div class="mt">⚖ {esc(size)}</div>
      <div class="pr">₹{esc(r.get("price"))}</div></div>'''

def outcome(i, nv, sv, vv, gold):
    if nv == "SAME" and sv == "SAME":                       # passed both name-judges → now needs picture + gold
        if gold: return ("split", "↔ SPLIT → single (gold set)", "o-split")
        if vv == "SAME": return ("recover", "✅ RECOVER → match (AI+picture)", "o-rec")
        if vv in ("DIFFERENT", "UNSURE"): return ("split", "↔ SPLIT → single (picture caught it)", "o-split")
        return ("recover", "✅ RECOVER → match", "o-rec")
    if nv == "DIFFERENT" and sv == "DIFFERENT": return ("split", "↔ SPLIT → single", "o-split")
    return ("hold", "⏸️ HOLD (judges disagree/unsure)", "o-hold")

cards = []; counts = {"recover": 0, "split": 0, "hold": 0}; subcats_by_cat = {}
idn = 0
for sub, v in SC.CONFIG.items():
    cat = v.get("category")
    if not cat: continue
    d = SC.out_dir(sub)
    idx = {}
    for a in APPS:
        for r in load(os.path.join(d, f"{a}_clean.json")): idx[(a, str(r["source_id"]))] = r
    # ID ALIGNMENT: enumerate over the PRE-recovery shown set (the state when the judges ran), so pair ids
    # match the judge/vision verdict files. The .pre_recover2 backup holds that state where recoveries were applied.
    shown = set()
    bak = os.path.join(d, "_shown_groups.json.pre_recover2")
    shown_src = bak if os.path.exists(bak) else os.path.join(d, "_shown_groups.json")
    for g in load(shown_src):
        for p, sid in g: shown.add((p, str(sid)))
    for m in load(os.path.join(d, "mapped.json")):
        if m.get("n_platforms", 0) < 2: continue
        items = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
        if all(it in shown for it in items): continue
        i = str(idn); idn += 1
        bucket = "price-gap" if "prices disagree" in (m.get("flag_reason") or "") else "other-held"
        nv = NEUTRAL.get(i, {}).get("verdict", "?"); nr = NEUTRAL.get(i, {}).get("reason", "")
        sv = SKEPTIC.get(i, {}).get("verdict", "?"); sr = SKEPTIC.get(i, {}).get("reason", "")
        vv = VISION.get(i, {}).get("verdict"); vr = VISION.get(i, {}).get("reason", "")
        gold = GOLD_PULLED.get(i)
        oc, oclabel, ocls = outcome(i, nv, sv, vv, gold); counts[oc] += 1
        subcats_by_cat.setdefault(cat, set()).add(sub)
        recs = [(p, idx.get((p, sid))) for p, sid in items]
        cols = "".join(appcol(p, r) for p, r in recs if r)
        names = " ".join((idx.get((p, sid), {}) or {}).get("name", "") for p, sid in items)
        card = (f'<div class="card {ocls}" data-cat="{esc(cat)}" data-sub="{esc(sub)}" data-oc="{oc}" '
                f'data-bucket="{bucket}" data-q="{esc(names.lower())}">'
                f'<div class="hd"><span class="badge {ocls}">{oclabel}</span>'
                f'<span class="bk">{bucket}</span><span class="sc">{esc(cat)} · {esc(sub)}</span></div>'
                f'<div class="apps">{cols}</div>'
                f'<div class="judges"><div class="j"><b>🧑‍⚖️ Judge A (neutral):</b> <span class="v v-{nv}">{nv}</span> — {esc(nr)}</div>'
                f'<div class="j"><b>🕵️ Judge B (skeptic):</b> <span class="v v-{sv}">{sv}</span> — {esc(sr)}</div>'
                + (f'<div class="j"><b>📷 Picture check:</b> <span class="v v-{vv}">{vv}</span> — {esc(vr)}</div>' if vv else '')
                + (f'<div class="j" style="color:#b91c1c"><b>📋 Gold set:</b> DIFFERENT — {esc(gold)}</div>' if gold else '')
                + '</div></div>')
        cards.append(card)

sc_json = json.dumps({c: sorted(subcats_by_cat[c]) for c in subcats_by_cat})
cats = sorted(subcats_by_cat)
OUT = os.path.join(SC.ROOT, "garuda-intel", "HELD_RESOLUTION.html")
page = f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Garuda — Held-Pile Resolution (double-verify)</title><style>
 :root{{--ink:#0f172a;--soft:#64748b;--line:#e2e8f0;--bg:#f1f5f9;--rec:#16a34a;--split:#ea580c;--hold:#d97706}}
 *{{box-sizing:border-box}} body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;background:var(--bg);color:var(--ink)}}
 header{{background:#0f172a;color:#fff;padding:18px 24px}} header h1{{margin:0;font-size:19px;font-weight:800}}
 header .sub{{color:#93c5fd;font-size:13px;margin-top:3px}}
 .stats{{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}} .stat{{background:#1e293b;border-radius:8px;padding:6px 12px;font-size:12.5px}} .stat b{{font-size:15px}}
 .bar{{position:sticky;top:0;z-index:9;background:#fff;border-bottom:1px solid var(--line);padding:12px 24px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
 select,input{{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff}} input{{flex:1;min-width:150px}}
 .tabs{{display:flex;gap:6px;flex-wrap:wrap}} .tab{{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 13px;font-size:13px;cursor:pointer;color:var(--soft)}} .tab.on{{background:#0f172a;color:#fff}}
 .count{{color:var(--soft);font-size:13px;margin-left:auto}}
 .grid{{padding:18px 24px;display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}}
 .card{{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px}}
 .card.o-rec{{border-left:4px solid var(--rec)}} .card.o-split{{border-left:4px solid var(--split)}} .card.o-hold{{border-left:4px solid var(--hold)}}
 .hd{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:9px}}
 .badge{{font-size:12px;font-weight:700;padding:3px 9px;border-radius:6px;color:#fff}} .badge.o-rec{{background:var(--rec)}} .badge.o-split{{background:var(--split)}} .badge.o-hold{{background:var(--hold)}}
 .bk{{font-size:11px;color:var(--soft);border:1px solid var(--line);border-radius:5px;padding:2px 7px}} .sc{{font-size:11px;color:var(--soft)}}
 .apps{{display:flex;gap:10px;flex-wrap:wrap}} .col{{flex:1;min-width:110px;border:1px solid var(--line);border-radius:9px;padding:8px;background:#fafafa}}
 .col img{{width:100%;height:90px;object-fit:contain;background:#fff;border-radius:7px;margin-bottom:6px}} .noimg{{height:90px;display:flex;align-items:center;justify-content:center;color:#cbd5e1;font-size:11px;background:#fff;border-radius:7px;margin-bottom:6px}}
 .app{{display:inline-block;font-size:10px;font-weight:700;color:#fff;padding:2px 7px;border-radius:5px;margin-bottom:5px;text-transform:capitalize}} .blinkit{{background:#f8cd1c;color:#333}} .instamart{{background:#fc8019}} .zepto{{background:#4b1e9e}}
 .nm{{font-size:12px;font-weight:600;line-height:1.3;min-height:30px}} .mt{{font-size:11px;color:var(--soft);margin-top:3px}} .pr{{font-size:12.5px;font-weight:700;margin-top:2px}}
 .judges{{margin-top:10px;font-size:12.5px;line-height:1.5}} .j{{padding:5px 0;border-top:1px solid var(--line)}}
 .v{{font-weight:700;padding:1px 6px;border-radius:4px}} .v-SAME{{background:#dcfce7;color:#166534}} .v-DIFFERENT{{background:#ffedd5;color:#9a3412}} .v-UNSURE{{background:#fef9c3;color:#854d0e}}
</style></head><body>
<header><h1>🧑‍⚖️ Garuda — Held-Pile Resolution (double-verify)</h1>
 <div class="sub">104 held products · two independent judges · read-only (no data changed)</div>
 <div class="stats"><span class="stat">✅ Recover→match <b>{counts['recover']}</b></span>
   <span class="stat">↔ Split→single <b>{counts['split']}</b></span>
   <span class="stat">⏸️ Hold <b>{counts['hold']}</b></span></div></header>
<div class="bar">
 <select id="cat"><option value="">All categories</option>{"".join(f'<option>{esc(c)}</option>' for c in cats)}</select>
 <select id="sub"><option value="">All subcategories</option></select>
 <select id="bucket"><option value="">Both piles</option><option value="price-gap">price-gap (unsure)</option><option value="other-held">other-held</option></select>
 <div class="tabs" id="tabs"><span class="tab on" data-o="">All</span><span class="tab" data-o="recover">Recover</span><span class="tab" data-o="split">Split</span><span class="tab" data-o="hold">Hold</span></div>
 <input id="q" placeholder="search product…"><span class="count" id="count"></span>
</div>
<div class="grid" id="grid">{"".join(cards)}</div>
<script>
 const SUBS={sc_json}; const catSel=document.getElementById('cat'),subSel=document.getElementById('sub'),bkSel=document.getElementById('bucket'),q=document.getElementById('q');
 const cardsEl=[...document.querySelectorAll('.card')]; let oc='';
 function fillSubs(){{const c=catSel.value;const list=c?(SUBS[c]||[]):[...new Set(Object.values(SUBS).flat())];subSel.innerHTML='<option value="">All subcategories</option>'+list.map(s=>`<option>${{s}}</option>`).join('');}}
 catSel.onchange=()=>{{fillSubs();f();}}; subSel.onchange=f; bkSel.onchange=f; q.oninput=f;
 document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>{{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('on'));t.classList.add('on');oc=t.dataset.o;f();}});
 function f(){{const c=catSel.value,s=subSel.value,b=bkSel.value,term=q.value.trim().toLowerCase();let n=0;
   cardsEl.forEach(el=>{{const ok=(!c||el.dataset.cat===c)&&(!s||el.dataset.sub===s)&&(!b||el.dataset.bucket===b)&&(!oc||el.dataset.oc===oc)&&(!term||el.dataset.q.includes(term));el.style.display=ok?'':'none';if(ok)n++;}});
   document.getElementById('count').textContent=n+' shown';}}
 fillSubs(); f();
</script></body></html>'''
open(OUT, "w").write(page)
print(f"HELD_RESOLUTION.html → {len(cards)} held pairs · recover {counts['recover']} · split {counts['split']} · hold {counts['hold']}")
print(f"→ {os.path.relpath(OUT, SC.ROOT)}")

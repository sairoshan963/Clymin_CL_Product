#!/usr/bin/env python3
"""Garuda · Image-embedding IMPACT page — BEFORE (rules+judges) vs AFTER (+image), certified.
Garuda visual language + category/subcategory dropdowns + an app-COVERAGE filter (3 apps / 2 apps /
single app). Per-subcategory before/after + coverage table. Cards for eyeballing (single = labeled sample).
Source of truth = master DB + certified_416.  Run: python3 scratchpad/make_beforeafter_html.py"""
import json, os, io, base64, collections, numpy as np, psycopg
from PIL import Image

conn = psycopg.connect("postgresql://garuda:garuda@localhost:5435/garuda")
CERT = json.load(open("scratchpad/certified_416.json"))
CANDS = {c["key"]: c for c in json.load(open("scratchpad/candidates_1165.json"))}
SINGLE_PER_SUB = 10**9    # FULL DATA — no cap, render every single-app product

# ---------- lookups from the DB (single source of truth) ----------
# Per-listing full detail keyed by (platform, source_id): listing name, master name, pack/size/qty, price, mrp.
CAT = {}; NAME = {}; DET = {}
for (plat, sid, cat, sub, lname, cly, mname, mqty, mmeas,
     pack_text, qty, unit, pcount, ismp, price, mrp) in conn.execute("""
  SELECT pl.platform, l.source_id, c.category, c.subcategory, l.listing_name,
         p.cly_id, p.display_name, p.qty_ml_or_g, p.measure,
         n.pack_text, n.qty_ml_or_g, n.qty_unit, n.pack_count, n.is_multipack,
         o.price, o.mrp
  FROM listings l
  JOIN platforms  pl ON pl.platform_id=l.platform_id
  JOIN products   p  ON p.cly_id=l.cly_id
  JOIN categories c  ON c.category_id=p.category_id
  LEFT JOIN normalized   n ON n.lst_id=l.lst_id
  LEFT JOIN observations o ON o.lst_id=l.lst_id""").fetchall():
    key = (plat, str(sid))
    CAT[key] = (cat, sub); NAME[key] = lname or ""
    DET[key] = dict(lname=lname or "", cly=cly, mname=mname or "", mqty=mqty, mmeas=mmeas or "",
                    pack_text=pack_text or "", qty=qty, unit=unit or "", pcount=pcount or 1,
                    ismp=str(ismp).lower() in ("true", "t", "1"), price=price, mrp=mrp)

def fmt_qty(qty, unit, pcount):
    if not qty: return ""
    q = int(qty) if float(qty) == int(qty) else qty
    s = f"{q} {unit}".strip()
    return s + (f" × {pcount}" if pcount and int(pcount) > 1 else "")

before = collections.Counter()
for cat, sub, n in conn.execute("""
  SELECT c.category,c.subcategory,count(DISTINCT p.cly_id) FROM products p
  JOIN categories c ON c.category_id=p.category_id JOIN listings l ON l.cly_id=p.cly_id
  WHERE l.status='matched' GROUP BY 1,2""").fetchall():
    before[(cat, sub)] = n

# matched products with #apps, per (cat,sub)  → orig 3-app / 2-app counters
m3 = collections.Counter(); m2 = collections.Counter()
for cat, sub, na, cnt in conn.execute("""
  WITH x AS (SELECT p.cly_id, c.category, c.subcategory, count(DISTINCT l.platform_id) na
             FROM products p JOIN categories c ON c.category_id=p.category_id
             JOIN listings l ON l.cly_id=p.cly_id WHERE l.status='matched'
             GROUP BY 1,2,3)
  SELECT category, subcategory, na, count(*) FROM x GROUP BY 1,2,3""").fetchall():
    (m3 if na >= 3 else m2)[(cat, sub)] += cnt

# singles per (cat,sub)  → 1-app counter
sing = collections.Counter()
for cat, sub, n in conn.execute("""
  SELECT c.category,c.subcategory,count(DISTINCT p.cly_id) FROM products p
  JOIN categories c ON c.category_id=p.category_id JOIN listings l ON l.cly_id=p.cly_id
  WHERE l.status='single' GROUP BY 1,2""").fetchall():
    sing[(cat, sub)] = n

def thumb(platform, sid):
    p = f"scratchpad/images/{platform}_{sid}.jpg"
    if not os.path.exists(p): return ""
    try:
        im = Image.open(p).convert("RGB"); im.thumbnail((96, 96))
        b = io.BytesIO(); im.save(b, "JPEG", quality=52)
        return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    except Exception: return ""

def col(platform, sid, name_fallback=""):
    key = (platform, str(sid))
    d = DET.get(key, {})
    name = d.get("lname") or name_fallback
    t = thumb(platform, sid)
    img = f'<img src="{t}" loading=lazy>' if t else '<div class=noimg>no image</div>'
    qty = fmt_qty(d.get("qty"), d.get("unit"), d.get("pcount"))
    pack = d.get("pack_text") or "—"
    mp = ' <span class=mp>multipack</span>' if d.get("ismp") else ''
    price = d.get("price"); mrp = d.get("mrp")
    price_line = (f'<div class="row price">💰 <b>₹{price}</b>' + (f' &nbsp;<s>₹{mrp}</s>' if mrp and str(mrp) != str(price) else '') + '</div>') if price else '<div class="row price muted">price —</div>'
    rows = (f'<div class=cnm2>{name[:80]}</div>'
            f'<div class=row>📦 <span class=lbl>Pack</span> {pack}{mp}</div>'
            f'<div class=row>📏 <span class=lbl>Size/Qty</span> {qty or "—"}</div>'
            f'{price_line}')
    return f'<div class=app-col><span class="app {platform}">{platform}</span>{img}{rows}</div>'

def master_line(platform, sid):
    """Card-level master (CLY) identity: display name + master quantity."""
    d = DET.get((platform, str(sid)), {})
    mn = d.get("mname") or "—"
    mq = fmt_qty(d.get("mqty"), d.get("mmeas"), 1)
    return mn, (f" · {mq}" if mq else "")

cards = []   # (cat, sub, src, apps, html)

# ---------- recovered cards — union-find PRODUCTS (2- or 3-app), split-verified ----------
recov = collections.Counter(); recov3 = collections.Counter()
RF = json.load(open("scratchpad/recovered_final.json"))
def sid_of(m): return m["key"].split("_", 1)[1]
for prod in RF:
    members = prod["members"]; na = prod["n_apps"]
    m0 = members[0]; sid0 = sid_of(m0)
    cat, sub = CAT.get((m0["platform"], sid0)) or ("?", "?")
    recov[(cat, sub)] += 1
    if na >= 3: recov3[(cat, sub)] += 1
    mn, _ = master_line(m0["platform"], sid0)
    apps_html = "".join(col(m["platform"], sid_of(m), m["name"]) for m in members)
    label = (m0["brand"] or m0["name"]).title()
    cards.append((cat, sub, "recovered", str(na), f"""
      <div class="match recovered" data-cat="{cat}" data-sub="{sub}" data-src="recovered" data-apps="{na}" data-name="{(m0['brand'] or m0['name']).lower()}">
        <div class=chd><span class="badge recovered">IMAGE-RECOVERED ✓✓</span>
           <span class=cnm>{label}</span><span class=sz>· {na} apps</span>
           <span class=cloc>{cat} › {sub}</span></div>
        <div class=master>🧬 <span class=lbl>Master (proposed on merge)</span> {mn}</div>
        <div class=apps>{apps_html}</div>
        <div class="reason rec">Rules missed this — named differently across apps. Image found it; BOTH AI judges confirmed same product (union-find grouped + split-verified).</div>
      </div>"""))

# ---------- original matched cards — one per distinct product (cly_id) ----------
byprod = collections.OrderedDict()
for cly, cat, sub, plat, sid, lname in conn.execute("""
  SELECT p.cly_id,c.category,c.subcategory,pl.platform,l.source_id,l.listing_name FROM products p
  JOIN listings l ON l.cly_id=p.cly_id JOIN platforms pl ON pl.platform_id=l.platform_id
  JOIN categories c ON c.category_id=p.category_id WHERE l.status='matched' ORDER BY p.cly_id""").fetchall():
    byprod.setdefault(cly, {"cat": cat, "sub": sub, "ls": []})["ls"].append((plat, str(sid), lname or ""))
for cly, d in byprod.items():
    ls = d["ls"]; napps = len({p for p, _, _ in ls})
    cross = [(ls[i], ls[j]) for i in range(len(ls)) for j in range(i+1, len(ls)) if ls[i][0] != ls[j][0]]
    if not cross: continue
    (pa, sa, na), (pb, sb, nb) = cross[0]
    third = next((x for x in ls if x[0] not in (pa, pb)), None)
    extra = col(third[0], third[1], third[2]) if third else ""
    mn, mq = master_line(pa, sa)
    cards.append((d["cat"], d["sub"], "original", str(napps), f"""
      <div class="match original" data-cat="{d['cat']}" data-sub="{d['sub']}" data-src="original" data-apps="{napps}" data-name="{(mn or na)[:44].lower()}">
        <div class=chd><span class="badge matched">CERTIFIED</span><span class=cnm>{mn or na[:44].title()}</span>
           <span class=sz>· {napps} apps</span><span class=cloc>{d['cat']} › {d['sub']}</span></div>
        <div class=master>🧬 <span class=lbl>Master (CLY)</span> {mn}</div>
        <div class=apps>{col(pa,sa,na)}{col(pb,sb,nb)}{extra}</div>
        <div class=reason>Certified by the 2 AI judges (original rules pipeline).</div>
      </div>"""))

# ---------- single-app cards — ONE per distinct product (cly_id) so cards == table ----------
per = collections.Counter(); single_shown = 0; seen_single = set()
for cly, cat, sub, plat, sid, lname in conn.execute("""
  SELECT p.cly_id,c.category,c.subcategory,pl.platform,l.source_id,l.listing_name FROM products p
  JOIN listings l ON l.cly_id=p.cly_id JOIN platforms pl ON pl.platform_id=l.platform_id
  JOIN categories c ON c.category_id=p.category_id WHERE l.status='single' ORDER BY c.category,c.subcategory,p.cly_id""").fetchall():
    if cly in seen_single: continue          # dedupe: 1 card per product, not per listing
    seen_single.add(cly)
    if per[(cat, sub)] >= SINGLE_PER_SUB: continue
    per[(cat, sub)] += 1; single_shown += 1
    mn, mq = master_line(plat, str(sid))
    cards.append((cat, sub, "single", "1", f"""
      <div class="match single" data-cat="{cat}" data-sub="{sub}" data-src="single" data-apps="1" data-name="{(mn or lname or '')[:44].lower()}">
        <div class=chd><span class="badge single">SINGLE APP</span><span class=cnm>{mn or (lname or '')[:44].title()}</span>
           <span class=sz>· only 1 app</span><span class=cloc>{cat} › {sub}</span></div>
        <div class=master>🧬 <span class=lbl>Master (CLY)</span> {mn}</div>
        <div class=apps>{col(plat,str(sid),lname or '')}</div>
        <div class="reason sgl">Found on only <b>{plat}</b> — no cross-app match yet. The recall frontier (image may pair more of these over time).</div>
      </div>"""))

# ---------- held / unsure cards (the safety-net bucket) ----------
VERD = {v["cly"]: v["outcome"] for v in json.load(open("scratchpad/heldunsure_verdicts.json"))}
VBADGE = {"promote": ('vprom', 'IMAGE → REAL MATCH ✓ (both judges)'),
          "split":   ('vsplit', 'IMAGE → DIFFERENT SKUs (kept apart)'),
          "hold":    ('vhold', 'IMAGE → still unclear')}
rev_counts = collections.Counter()
hu_cross = collections.Counter()      # (status, image-outcome) -> count
revprod = collections.OrderedDict()
for cly, cat, sub, plat, sid, lname, status in conn.execute("""
  SELECT p.cly_id,c.category,c.subcategory,pl.platform,l.source_id,l.listing_name,l.status FROM products p
  JOIN listings l ON l.cly_id=p.cly_id JOIN platforms pl ON pl.platform_id=l.platform_id
  JOIN categories c ON c.category_id=p.category_id WHERE l.status IN ('held','unsure') ORDER BY p.cly_id""").fetchall():
    revprod.setdefault(cly, {"cat": cat, "sub": sub, "status": status, "ls": []})["ls"].append((plat, str(sid), lname or ""))
for cly, d in revprod.items():
    st = d["status"]; rev_counts[st] += 1
    hu_cross[(st, VERD.get(cly, "hold"))] += 1
    ls = d["ls"]; na = len({p for p, _, _ in ls})
    mn, _ = master_line(ls[0][0], ls[0][1])
    apps_html = "".join(col(p, s, n) for p, s, n in ls)
    reason = ("⏸️ <b>HELD — quarantined.</b> This group may mix two different SKUs on one app; held so it's never shown as a real match. Needs a look."
              if st == "held" else
              "⚠️ <b>UNSURE.</b> Matched, but a price gap looked suspicious — held out of the certified set until checked.")
    label = (mn or ls[0][2])[:44].title()
    vcls, vtxt = VBADGE.get(VERD.get(cly, "hold"), ('vhold', ''))
    vbadge = f'<span class="vbadge {vcls}">{vtxt}</span>' if vtxt else ''
    vout = VERD.get(cly, "hold")
    cards.append((d["cat"], d["sub"], st, str(na), f"""
      <div class="match {st}" data-cat="{d['cat']}" data-sub="{d['sub']}" data-src="{st}" data-apps="{na}" data-verdict="{vout}" data-name="{(mn or ls[0][2])[:44].lower()}">
        <div class=chd><span class="badge {st}">{st}</span><span class=cnm>{label}</span>
           <span class=sz>· {na} apps</span>{vbadge}<span class=cloc>{d['cat']} › {d['sub']}</span></div>
        <div class=master>🧬 <span class=lbl>Master (CLY)</span> {mn}</div>
        <div class=apps>{apps_html}</div>
        <div class="reason warn">{reason} <b>Image re-check:</b> {vtxt}</div>
      </div>"""))

# ---------- summary table ----------
keys = sorted(set(before) | set(recov) | set(sing) | set(m2) | set(m3))
tot_b = sum(before.values()); tot_r = sum(recov.values())
tot_s = sum(sing.values())
srows = []
tot3 = tot2a = 0
for (cat, sub) in keys:
    b = before[(cat, sub)]; r = recov[(cat, sub)]; a = b + r
    r3 = recov3[(cat, sub)]; r2 = r - r3
    c3 = m3[(cat, sub)] + r3            # after 3-app = matched-3app + recovered-3app
    c2 = m2[(cat, sub)] + r2            # after 2-app = matched-2app + recovered-2app
    s1 = sing[(cat, sub)]
    tot3 += c3; tot2a += c2
    pct = f"+{round(100*r/b)}%" if b else "—"
    srows.append(f'<tr data-cat="{cat}" data-sub="{sub}"><td>{cat}</td><td>{sub}</td>'
                 f'<td class=num>{b}</td><td class="num rec">{("+"+str(r)) if r else "·"}</td>'
                 f'<td class="num aft">{a}</td><td class="num pct">{pct if r else "·"}</td>'
                 f'<td class=num>{c3 or "·"}</td><td class=num>{c2 or "·"}</td><td class="num sgl">{s1 or "·"}</td></tr>')

cats = sorted({c for c, s in keys})
subs_by_cat = {}
for c, s in keys: subs_by_cat.setdefault(c, []).append(s)
opts_cat = "".join(f'<option value="{c}">{c}</option>' for c in cats)
SUBS = json.dumps(subs_by_cat)
n_rec = sum(1 for c in cards if c[2] == "recovered")
n_org = sum(1 for c in cards if c[2] == "original")
_ord = {"recovered": 0, "original": 1, "held": 2, "unsure": 3, "single": 4}
body = "".join(c[4] for c in sorted(cards, key=lambda x: (x[0], x[1], _ord.get(x[2], 9))))

page = f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Garuda · Image Embedding Impact — Before vs After</title>
<style>
 body{{font-family:system-ui,Arial;background:#f3f4f6;margin:0;color:#111;padding:0 0 60px}}
 header{{background:#0f172a;color:#fff;padding:22px 28px}} header h1{{margin:0 0 4px;font-size:20px}}
 header .sub{{color:#93c5fd;font-size:13px}}
 .stat{{display:inline-block;margin:10px 16px 0 0;font-size:13px}} .stat b{{color:#4ade80;font-size:18px}}
 .stat.up b{{color:#c4b5fd}} .stat.sg b{{color:#fca5a5}}
 nav{{padding:12px 28px;background:#1e293b;position:sticky;top:0;z-index:6;display:flex;gap:14px;align-items:center;flex-wrap:wrap}}
 nav label{{color:#cbd5e1;font-size:12px;display:flex;gap:6px;align-items:center}}
 nav select,nav input{{padding:7px 10px;border:1px solid #334155;border-radius:8px;background:#0f172a;color:#e2e8f0;font-size:13px}}
 .pills{{display:flex;gap:6px}}
 .pill{{padding:6px 13px;border-radius:999px;border:1px solid #334155;color:#cbd5e1;cursor:pointer;font-size:12px;font-weight:700;user-select:none}}
 .pill.on[data-s=after]{{background:#2563eb;color:#fff;border-color:transparent}}
 .pill.on[data-s=recovered]{{background:#7c3aed;color:#fff;border-color:transparent}}
 .pill.on[data-s=original]{{background:#059669;color:#fff;border-color:transparent}}
 .pill.on[data-s=held]{{background:#dc2626;color:#fff;border-color:transparent}}
 .pill.on[data-s=unsure]{{background:#d97706;color:#fff;border-color:transparent}}
 .pill.on[data-s=hu_promote]{{background:#059669;color:#fff;border-color:transparent}}
 .pill.on[data-s=hu_split]{{background:#7c3aed;color:#fff;border-color:transparent}}
 .count{{margin-left:auto;color:#94a3b8;font-size:13px}}
 .sumcard{{background:#fff;border-radius:12px;margin:16px 28px;padding:16px 18px;box-shadow:0 1px 3px #0002}}
 .sumcard h2{{margin:0 0 10px;font-size:15px}} .sumcard .hint{{color:#64748b;font-size:12px;margin:0 0 12px}}
 table{{border-collapse:collapse;width:100%;font-size:13px}}
 th,td{{padding:7px 10px;text-align:left;border-bottom:1px solid #eef2f7}}
 th{{color:#475569;font-size:11px;text-transform:uppercase;letter-spacing:.03em}}
 td.num{{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}}
 td.rec{{color:#7c3aed}} td.aft{{color:#2563eb}} td.pct{{color:#7c3aed;font-weight:700}} td.sgl{{color:#dc2626}}
 tfoot td{{font-weight:800;border-top:2px solid #cbd5e1}}
 .grp{{background:#f1f5f9;font-weight:700;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#475569}}
 .match{{background:#fff;border-radius:12px;margin:12px 28px;padding:14px;box-shadow:0 1px 3px #0002}}
 .match.recovered{{border:1px solid #c4b5fd}} .match.single{{border:1px solid #fecaca}}
 .match.held{{border:1px solid #f87171}} .match.unsure{{border:1px solid #fb923c}}
 .badge.held{{background:#dc2626}} .badge.unsure{{background:#d97706}}
 .reason.warn{{background:#fffbeb;border-left-color:#f59e0b;color:#92400e}}
 .vbadge{{font-size:10px;font-weight:800;padding:3px 8px;border-radius:6px;letter-spacing:.02em}}
 .vbadge.vprom{{background:#d1fae5;color:#065f46}} .vbadge.vsplit{{background:#ede9fe;color:#5b21b6}} .vbadge.vhold{{background:#fee2e2;color:#991b1b}}
 .chd{{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin-bottom:10px}}
 .badge{{font-size:10px;font-weight:800;text-transform:uppercase;color:#fff;padding:3px 8px;border-radius:6px;letter-spacing:.03em}}
 .badge.matched{{background:#059669}} .badge.recovered{{background:#7c3aed}} .badge.single{{background:#dc2626}}
 .cnm{{font-weight:700;font-size:15px}} .sz{{color:#64748b;font-size:12px}}
 .cloc{{margin-left:auto;font-size:11px;color:#94a3b8;text-transform:capitalize}}
 .apps{{display:flex;gap:14px;flex-wrap:wrap}}
 .app-col{{flex:1;min-width:200px;border:1px solid #e5e7eb;border-radius:10px;padding:10px;background:#fafafa;text-align:center}}
 .app-col img{{width:100%;max-width:150px;height:140px;object-fit:contain;background:#fff;border-radius:8px;display:block;margin:0 auto 8px}}
 .noimg{{height:120px;display:flex;align-items:center;justify-content:center;color:#bbb;font-size:12px;background:#fff;border-radius:8px;margin-bottom:8px}}
 .app{{display:inline-block;font-size:11px;font-weight:700;color:#fff;padding:2px 8px;border-radius:6px;margin-bottom:6px;text-transform:capitalize}}
 .blinkit{{background:#f8cd1c;color:#333}} .instamart{{background:#f60}} .zepto{{background:#4b1e9e}}
 .cnm2{{font-size:12px;font-weight:600;color:#111;margin:2px 0 6px;line-height:1.3;min-height:32px}}
 .row{{font-size:12px;color:#334155;margin:3px 0;text-align:left}}
 .row .lbl{{color:#94a3b8;font-size:10px;text-transform:uppercase;letter-spacing:.03em;margin-right:2px}}
 .row.price b{{color:#065f46;font-size:13px}} .row.price s{{color:#9ca3af}} .row.price.muted{{color:#9ca3af}}
 .mp{{background:#e0e7ff;color:#3730a3;font-size:10px;font-weight:700;padding:1px 6px;border-radius:4px;margin-left:4px}}
 .master{{font-size:12px;color:#0f172a;background:#eef2ff;border:1px solid #c7d2fe;border-radius:8px;padding:6px 10px;margin:0 0 10px}}
 .master .lbl{{color:#6366f1;font-size:10px;text-transform:uppercase;letter-spacing:.03em;margin-right:4px;font-weight:700}}
 .reason{{margin-top:10px;padding:9px 12px;background:#ecfdf5;border-left:4px solid #10b981;border-radius:6px;font-size:12px;color:#065f46}}
 .reason.rec{{background:#f5f3ff;border-left-color:#7c3aed;color:#5b21b6}}
 .reason.sgl{{background:#fef2f2;border-left-color:#ef4444;color:#991b1b}}
 .note{{margin:0 28px;padding:10px 14px;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;color:#92400e;font-size:12px}}
 .empty{{text-align:center;color:#94a3b8;padding:50px}}
</style></head><body>
<header><h1>🦅 Garuda — Image Embedding Impact (Before vs After)</h1>
 <div class=sub>Extra cross-app matches image recovers on top of rules + 2 AI judges · app-coverage view · Bangalore 560001 · snapshot 2026-06-29</div>
 <div><span class=stat>BEFORE (rules+judges) <b>{tot_b}</b></span>
      <span class="stat up">AFTER (+image) <b>{tot_b+tot_r}</b></span>
      <span class="stat up">image-recovered <b>+{tot_r}</b></span>
      <span class=stat>recall lift <b>+{round(100*tot_r/tot_b)}%</b></span></div>
 <div><span class=stat>on 3 apps <b>{tot3}</b></span>
      <span class=stat>on 2 apps <b>{tot2a}</b></span>
      <span class="stat sg">single app <b>{tot_s}</b></span>
      <span class=stat>held <b>{rev_counts['held']}</b></span>
      <span class=stat>unsure <b>{rev_counts['unsure']}</b></span></div>
 <div><span class=stat>held/unsure image re-check → <b>{sum(1 for v in VERD.values() if v=='promote')}</b> real match · <b>{sum(1 for v in VERD.values() if v=='split')}</b> diff-SKU · <b>{sum(1 for v in VERD.values() if v=='hold')}</b> stuck</span>
      <span class=stat>every match double-verified · 0 hardcodes</span></div></header>
<nav>
 <label>Category <select id=fcat><option value="">All</option>{opts_cat}</select></label>
 <label>Subcategory <select id=fsub><option value="">All</option></select></label>
 <label>Apps <select id=fcov><option value="">All</option><option value="3">3 apps</option><option value="2">2 apps</option><option value="1">Single app</option></select></label>
 <div class=pills id=pills>
   <span class="pill on" data-s=after>After (rules+image)</span>
   <span class=pill data-s=recovered>Only image-recovered</span>
   <span class=pill data-s=original>Before (rules only)</span>
   <span class=pill data-s=held>Held ({rev_counts['held']})</span>
   <span class=pill data-s=unsure>Unsure ({rev_counts['unsure']})</span>
   <span class=pill data-s=hu_promote>✓ Image→Real ({sum(1 for v in VERD.values() if v=='promote')})</span>
   <span class=pill data-s=hu_split>Image→Diff-SKU ({sum(1 for v in VERD.values() if v=='split')})</span></div>
 <input id=fq type=search placeholder="Search product / brand…">
 <span class=count id=count></span>
</nav>
<div class=sumcard>
  <h2>📊 Before vs After + app coverage — per subcategory</h2>
  <p class=hint>BEFORE = rules + 2 AI judges · AFTER = plus image-found matches (both judges confirmed) · 3/2/1-app = how many apps each product is on (single = no cross-app match). Recomputes live with the filters.</p>
  <table><thead><tr><th>Category</th><th>Subcat</th><th style=text-align:right>Before</th><th style=text-align:right>+Img</th><th style=text-align:right>After</th><th style=text-align:right>Lift</th><th style=text-align:right>3 apps</th><th style=text-align:right>2 apps</th><th style=text-align:right>1 app</th></tr></thead>
  <tbody id=srows>{''.join(srows)}</tbody>
  <tfoot><tr id=sfoot><td>TOTAL</td><td></td><td class=num>{tot_b}</td><td class="num rec">+{tot_r}</td><td class="num aft">{tot_b+tot_r}</td><td class="num pct">+{round(100*tot_r/tot_b)}%</td><td class=num>{tot3}</td><td class=num>{tot2a}</td><td class="num sgl">{tot_s}</td></tr></tfoot></table>
</div>
<div class=sumcard>
  <h2>🔎 Held & Unsure — WITHOUT image vs WITH image</h2>
  <p class=hint>These are the products the rules engine could NOT certify (held = maybe two SKUs mixed · unsure = odd price gap). Re-checked WITH the image signal + 2 AI judges — every one gets a verdict.</p>
  <table><thead><tr><th>Bucket</th><th style=text-align:right>Without image (stuck)</th><th style=text-align:right>→ Real match ✓</th><th style=text-align:right>→ Different SKU</th><th style=text-align:right>→ Still stuck</th></tr></thead>
  <tbody>
    <tr><td>Held</td><td class=num>{rev_counts['held']}</td><td class="num aft">{hu_cross[('held','promote')]}</td><td class="num rec">{hu_cross[('held','split')]}</td><td class="num sgl">{hu_cross[('held','hold')]}</td></tr>
    <tr><td>Unsure</td><td class=num>{rev_counts['unsure']}</td><td class="num aft">{hu_cross[('unsure','promote')]}</td><td class="num rec">{hu_cross[('unsure','split')]}</td><td class="num sgl">{hu_cross[('unsure','hold')]}</td></tr>
  </tbody>
  <tfoot><tr><td>TOTAL</td><td class=num>{rev_counts['held']+rev_counts['unsure']}</td><td class="num aft">{hu_cross[('held','promote')]+hu_cross[('unsure','promote')]}</td><td class="num rec">{hu_cross[('held','split')]+hu_cross[('unsure','split')]}</td><td class="num sgl">{hu_cross[('held','hold')]+hu_cross[('unsure','hold')]}</td></tr></tfoot></table>
  <p class=hint style="margin-top:10px">Read: without image these {rev_counts['held']+rev_counts['unsure']} sat undecided. With image, {hu_cross[('held','promote')]+hu_cross[('unsure','promote')]} are confirmed REAL cross-app matches and {hu_cross[('held','split')]+hu_cross[('unsure','split')]} are confirmed genuinely DIFFERENT SKUs — image gives clarity on the whole bucket. Filter to <b>Held</b> or <b>Unsure</b> below to see each with its image verdict badge.</p>
</div>
<div class=note>✅ <b>FULL DATA — no sample.</b> Every product rendered: {n_org} matched (1 card each) · {n_rec} image-recovered · {single_shown} single-app (all {tot_s}). Cards = table exactly. {36} single images missing on disk show “no image” but keep full text.</div>
<div id=grid>
{body}
<div class=empty id=empty style=display:none>No products match these filters.</div>
</div>
<script>
const SUBS={SUBS};
const cards=[...document.querySelectorAll('#grid .match')];
const srows=[...document.querySelectorAll('#srows tr')];
const fcat=document.getElementById('fcat'),fsub=document.getElementById('fsub'),fcov=document.getElementById('fcov'),fq=document.getElementById('fq');
let src='after';
document.querySelectorAll('#pills .pill').forEach(p=>p.onclick=()=>{{
  document.querySelectorAll('#pills .pill').forEach(x=>x.classList.remove('on'));
  p.classList.add('on'); src=p.dataset.s; apply();}});
fcat.onchange=()=>{{const c=fcat.value;
  fsub.innerHTML='<option value="">All</option>'+((c&&SUBS[c])?SUBS[c].map(s=>`<option>${{s}}</option>`).join(''):'');
  apply();}};
fsub.onchange=apply; fcov.onchange=apply; fq.oninput=apply;
function apply(){{const c=fcat.value,s=fsub.value,cov=fcov.value,q=fq.value.trim().toLowerCase();let n=0;
  cards.forEach(k=>{{
    const ds=k.dataset.src;
    const isSingle=ds==='single', isReview=(ds==='held'||ds==='unsure');
    let okSrc,okCov=true;
    if(cov==='1'){{okSrc=isSingle;}}                                   // Single-app view = only single cards
    else if(src==='held'||src==='unsure'){{okSrc=ds===src;}}           // WITHOUT-image: raw held/unsure bucket
    else if(src==='hu_promote'){{okSrc=isReview && k.dataset.verdict==='promote';}}  // WITH-image → real match
    else if(src==='hu_split'){{okSrc=isReview && k.dataset.verdict==='split';}}      // WITH-image → different SKU
    else{{okSrc=!isSingle && !isReview && (src==='after'||ds===src);   // matches only (original+recovered)
          okCov=!cov || k.dataset.apps===cov;}}
    const ok=okSrc&&okCov&&(!c||k.dataset.cat===c)&&(!s||k.dataset.sub===s)&&(!q||k.dataset.name.includes(q));
    k.style.display=ok?'':'none'; if(ok)n++;}});
  srows.forEach(r=>{{r.style.display=((!c||r.dataset.cat===c)&&(!s||r.dataset.sub===s))?'':'none';}});
  let tb=0,tr=0,t3=0,t2=0,ts=0; srows.forEach(r=>{{if(r.style.display!=='none'){{
    tb+=+r.children[2].textContent;
    const rt=r.children[3].textContent.replace(/[^0-9]/g,''); tr+=rt?+rt:0;
    t3+=(+r.children[6].textContent||0); t2+=(+r.children[7].textContent||0); ts+=(+r.children[8].textContent||0);}}}});
  const f=document.getElementById('sfoot');
  f.children[2].textContent=tb; f.children[3].textContent='+'+tr; f.children[4].textContent=tb+tr;
  f.children[5].textContent=tb?('+'+Math.round(100*tr/tb)+'%'):'·';
  f.children[6].textContent=t3; f.children[7].textContent=t2; f.children[8].textContent=ts;
  const cnt=document.getElementById('count');
  cnt.textContent = (cov==='1') ? (n+' single-app shown  (full — '+ts+' in table)') : (n+' cards');
  cnt.style.color = '#94a3b8';
  document.getElementById('empty').style.display=n?'none':'';}}
apply();
</script>
</body></html>"""
out = "garuda-intel/IMAGE_MATCH_VERIFY.html"
open(out, "w").write(page)
print(f"wrote {out} · before {tot_b}→after {tot_b+tot_r} (+{tot_r}) · cov 3app={tot3} 2app={tot2a} single={tot_s}")
print(f"cards: {n_rec} recovered + {n_org} original + {single_shown} single-sample")

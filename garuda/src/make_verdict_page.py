#!/usr/bin/env python3
"""
Garuda · REVIEW VERDICTS page — the 318-agent adversarial review of all held/split/unsure products.
For each item: the listings the build grouped, the JUDGE's verdict+reason, and the SKEPTIC's refutation
(when a match was proposed). Grouped by final decision so the recovery is fully auditable by eye.
Writes garuda-intel/REVIEW_VERDICTS.html.
"""
import os, json, html
BASE = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad"
TASK = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/tasks/wjj14s642.output"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

idx = {r["i"]: r for r in json.load(open(f"{BASE}/brief_index.json"))}
items = json.load(open(f"{BASE}/review_items.json"))
results = json.load(open(TASK))["result"]
esc = lambda s: html.escape(str(s or ""))

MATCH_SURFACING = {"RECOVER_SINGLE_MATCH", "RECOVER_MULTIPLE_MATCHES", "PRICE_GAP_TRUE_MATCH", "SAME_APP_DUP"}
RESTORE = {"RECOVER_SINGLE_MATCH", "RECOVER_MULTIPLE_MATCHES", "PRICE_GAP_TRUE_MATCH"}


def final_of(r):
    jv = (r.get("judge") or {}).get("verdict", "NULL")
    ver = r.get("verify")
    if jv in MATCH_SURFACING and ver and ver.get("agree") is False:
        return "REFUTED_HOLD"
    return jv


SECT = [
    ("RESTORE", "real matches to RESTORE", "#065f46", "#10b981"),
    ("KEEP_AS_IS", "correctly held / split (different products)", "#6b7280", "#9ca3af"),
    ("REFUTED_HOLD", "skeptic REFUTED the match → stays held", "#991b1b", "#ef4444"),
    ("SAME_APP_DUP", "same-app duplicate → single", "#1e3a8a", "#3b82f6"),
    ("PRICE_GAP_NOT_MATCH", "price gap = genuinely different", "#92400e", "#f59e0b"),
]


def sect_of(fin):
    if fin in RESTORE:
        return "RESTORE"
    return fin


buckets = {k: [] for k, *_ in SECT}
for r in results:
    i = r["i"]
    fin = final_of(r)
    s = sect_of(fin)
    if s not in buckets:
        buckets[s] = []
    it = items[i]
    listings = "".join(
        f'<div class="l"><span class="app {l["app"]}">{esc(l["app"])}</span> {esc(l["name"])} '
        f'<span class="pr">₹{esc(l["price"])}</span></div>' for l in it["listings"])
    j = r.get("judge") or {}
    v = r.get("verify") or {}
    jreason = f'<div class="rr"><b>Judge → {esc(j.get("verdict"))}</b> ({esc(j.get("confidence"))}): {esc(j.get("reason"))}</div>'
    vreason = ""
    if v:
        ag = "agreed" if v.get("agree") else "REFUTED"
        vreason = f'<div class="rr sk"><b>Skeptic → {ag}</b>: {esc(v.get("reason"))}</div>'
    card = (f'<div class="card"><div class="hd"><span class="id">{esc(it["id"])}</span> '
            f'<span class="nm">{esc(it["product_name"])}</span> '
            f'<span class="sub">{esc(it["subcategory"])} · was {esc(it["bucket"])}</span></div>'
            f'<div class="ls">{listings}</div>{jreason}{vreason}</div>')
    buckets[s].append(card)

total = len(results)
nav = " ".join(f'<a href="#{k}" style="color:{c2}">{lbl} ({len(buckets[k])})</a>' for k, lbl, c1, c2 in SECT if buckets.get(k))
body = ""
for k, lbl, c1, c2 in SECT:
    if not buckets.get(k):
        continue
    body += f'<h2 id="{k}" style="color:{c1};border-color:{c2}">{lbl} — {len(buckets[k])}</h2>' + "".join(buckets[k])

htmlout = f"""<!doctype html><meta charset=utf-8><title>Garuda · Review Verdicts</title>
<style>
 body{{font:14px/1.5 system-ui,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#111}}
 header{{background:#0b1220;color:#fff;padding:20px 26px}}
 header h1{{margin:0 0 6px;font-size:20px}} .sum{{color:#cbd5e1;font-size:13px}}
 nav{{position:sticky;top:0;background:#111827;padding:10px 26px;display:flex;gap:18px;flex-wrap:wrap;font-size:13px;z-index:5}}
 nav a{{text-decoration:none;font-weight:600}}
 main{{max-width:1000px;margin:0 auto;padding:20px}}
 h2{{margin:26px 0 12px;padding-bottom:6px;border-bottom:3px solid;font-size:16px}}
 .card{{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:12px 14px;margin:10px 0;box-shadow:0 1px 2px rgba(0,0,0,.04)}}
 .hd{{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin-bottom:8px}}
 .id{{font:11px monospace;color:#6b7280}} .nm{{font-weight:700}} .sub{{font-size:11px;color:#9ca3af;margin-left:auto}}
 .ls{{background:#f9fafb;border-radius:6px;padding:6px 8px;margin-bottom:8px}}
 .l{{padding:2px 0;font-size:12.5px}} .pr{{color:#059669;font-weight:600}}
 .app{{display:inline-block;min-width:64px;font-size:10px;font-weight:700;text-transform:uppercase;padding:1px 5px;border-radius:3px;color:#fff}}
 .app.blinkit{{background:#f7c948;color:#111}} .app.instamart{{background:#f5793a}} .app.zepto{{background:#7b3fe4}}
 .rr{{font-size:12.5px;padding:6px 8px;border-left:3px solid #10b981;background:#f0fdf4;border-radius:0 4px 4px 0;margin-top:4px}}
 .rr.sk{{border-color:#ef4444;background:#fef2f2}}
</style>
<header><h1>Garuda · Adversarial Review of Held / Split / Unsure</h1>
<div class=sum>318 agents · {total} products · each judged, then a skeptic tried to refute every proposed match.
<b>{len(buckets["RESTORE"])}</b> real matches to restore · <b>{len(buckets["KEEP_AS_IS"])}</b> correctly held · <b>{len(buckets["REFUTED_HOLD"])}</b> skeptic-saved · <b>{len(buckets["SAME_APP_DUP"])}</b> dup→single · <b>{len(buckets["PRICE_GAP_NOT_MATCH"])}</b> price-mismatch</div></header>
<nav>{nav}</nav><main>{body}</main>"""
out = os.path.join(ROOT, "garuda-intel", "REVIEW_VERDICTS.html")
open(out, "w").write(htmlout)
print(f"→ wrote {os.path.relpath(out, ROOT)}  ({total} verdicts)")

#!/usr/bin/env python3
"""
Garuda · NEW-CATEGORY edge detector — the "confirm after each category" report.
After a category is mapped, this surfaces the SHORT list of things a human should confirm, so nobody has to
hunt for edge cases by eye. It flags (all data-driven, from the engine output):

  🔤 SYNONYM CANDIDATES   — fuzzy-close distinctive tokens NOT already in veda (zeera↔jeera, katli↔katri)
  🔢 SPEC PATTERNS        — numeric specs (%, ratios) that act as a variant axis — confirm they're handled
  🔗 SUSPICIOUS MERGES    — a matched product whose app names differ a lot (possible OVER-merge)
  ✂️  SUSPICIOUS SPLITS    — near-identical products sitting apart on different apps (possible OVER-split)
  🏷️  NEW DISTINCTIVE WORDS — frequent variant words not in veda's flavour list (candidate new flavours)

You confirm the short list; confirmed synonyms/flavours go into veda, decisions into the gold set (locked).

Run:  GARUDA_CATEGORY=chips-namkeen python3 garuda/src/new_category_review.py     (omit → all categories)
Writes garuda-intel/NEW_CATEGORY_REVIEW.md
"""
import os, json, re, sys
from difflib import SequenceMatcher
from collections import Counter, defaultdict
import subcategories as SC
import veda

ONLY = os.environ.get("GARUDA_CATEGORY")
_V = veda.variant_config()
KNOWN_FLAV = set(_V["flavours"]) | set(_V.get("flavour_synonyms", {}).keys()) | set(_V.get("flavour_synonyms", {}).values())
KNOWN_SYN = {tuple(sorted((k, v))) for k, v in _V.get("flavour_synonyms", {}).items()}
STOP = {"of", "the", "with", "and", "a", "for", "pack", "combo", "x", "ml", "l", "g", "kg", "gm", "ltr",
        "litre", "liter", "gram", "grams", "pcs", "pc", "free", "new", "value", "tetra", "tetrapack",
        "tetrapak", "box", "pouch", "jar", "refill", "carton", "ready", "eat", "buy", "get", "offer",
        "crunchy", "crispy", "snack", "snacks", "bottle", "pet", "tpk", "carbonated", "aerated",
        "flavoured", "flavored", "multipack", "refreshing"}
_PCT = re.compile(r'(\d{1,3})\s*(?:%|percent\b)')
_SPEC = re.compile(r'\d{1,3}\s*(?:%|percent|:\s*\d|ply|spf|watt|w\b)')


def name_sim(x, y):
    x, y = (x or "").lower(), (y or "").lower()
    seq = SequenceMatcher(None, x, y).ratio()
    tx, ty = set(re.findall(r"[a-z0-9]+", x)), set(re.findall(r"[a-z0-9]+", y))
    jac = len(tx & ty) / len(tx | ty) if (tx or ty) else 0
    return max(seq, jac)


cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
if ONLY:
    cats = [c for c in cats if c == ONLY]

out = ["# Garuda · New-Category Review — confirm these, then they lock into veda + the gold set\n"]
for cat in cats:
    subs = [k for k, v in SC.CONFIG.items() if v.get("category") == cat]
    items, masters = [], []
    for sub in subs:
        d = SC.out_dir(sub)
        nf = os.path.join(d, "normalized.json")
        mf = os.path.join(d, "mapped.json")
        if os.path.exists(nf):
            items += json.load(open(nf))
        if os.path.exists(mf):
            masters += json.load(open(mf))
    if not items:
        continue
    df = Counter(); ntot = len(items) or 1
    for it in items:
        toks = _PCT.sub(r'pct\1', (it.get("norm_name") or "").lower()).split()
        df.update(set(toks))
    def distinctive(it):
        bt = set((it.get("norm_brand") or "").split()); o = set()
        for t in set(_PCT.sub(r'pct\1', (it.get("norm_name") or "").lower()).split()):
            if t in bt or t in STOP or len(t) < 3 or t.isdigit() or df[t] / ntot >= 0.6:
                continue
            o.add(t)
        return o

    R = [f"\n## {cat}  ({len(items)} listings, {len(masters)} masters)\n"]

    # 🔤 synonym candidates
    dtoks = [t for t, c in df.items() if 2 <= c and df[t] / ntot < 0.6 and t.isalpha() and len(t) >= 4]
    syn = []
    for i in range(len(dtoks)):
        for j in range(i + 1, len(dtoks)):
            a, b = dtoks[i], dtoks[j]
            if tuple(sorted((a, b))) in KNOWN_SYN:
                continue
            r = SequenceMatcher(None, a, b).ratio()
            if 0.80 <= r < 1.0:
                syn.append((round(r, 2), a, b))
    syn.sort(reverse=True)
    if syn:
        R.append("**🔤 SYNONYM CANDIDATES** (confirm same meaning → add to veda `flavour_synonyms`):")
        R += [f"   - `{a}` ~ `{b}`  (sim {r})" for r, a, b in syn[:10]]

    # 🔢 spec patterns
    specs = Counter()
    for it in items:
        for m in _SPEC.findall((it.get("norm_name") or "").lower()):
            pass
        for m in re.findall(r'\d{1,3}\s*%|\d{1,3}\s*:\s*\d{1,3}|\d{1,3}\s*ply|spf\s*\d+', (it.get("norm_name") or "").lower()):
            specs[re.sub(r'\d+', 'N', m.strip())] += 1
    if specs:
        R.append("\n**🔢 SPEC PATTERNS** (numeric variant axis — confirm handled, not merged across values):")
        R += [f"   - pattern `{p}` — {c} listings" for p, c in specs.most_common(6)]

    # 🔗 suspicious merges (matched master, app names differ a lot)
    smerge = []
    for m in masters:
        if m.get("n_platforms", 0) >= 2:
            nms = [e.get("name", "") for e in m["matches"].values()]
            sims = [name_sim(nms[i], nms[j]) for i in range(len(nms)) for j in range(i + 1, len(nms))]
            if sims and min(sims) < 0.5:
                smerge.append((round(min(sims), 2), m["display_name"], nms))
    smerge.sort()
    if smerge:
        R.append("\n**🔗 SUSPICIOUS MERGES** (matched but app names differ — verify NOT over-merged):")
        R += [f"   - ({s}) {dn[:34]} → {' | '.join(n[:26] for n in nms)}" for s, dn, nms in smerge[:8]]

    # ✂️ suspicious splits (near-identical, different single masters, diff apps)
    by = defaultdict(list)
    for m in masters:
        if m.get("n_platforms", 0) == 1:
            by[(m.get("brand"), m.get("qty_ml_or_g"), m.get("pack_count"))].append(m)
    ssplit = []
    for grp in by.values():
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                a, b = grp[i], grp[j]
                if list(a["matches"])[0] == list(b["matches"])[0]:
                    continue
                s = name_sim(a["display_name"], b["display_name"])
                if s >= 0.9:
                    ssplit.append((round(s, 2), a["display_name"], b["display_name"]))
    ssplit.sort(reverse=True)
    if ssplit:
        R.append("\n**✂️ SUSPICIOUS SPLITS** (near-identical, apart on different apps — verify NOT over-split):")
        R += [f"   - ({s}) {x[:30]}  ⟂  {y[:30]}" for s, x, y in ssplit[:8]]

    # 🏷️ new distinctive words not in veda
    freq = Counter()
    for it in items:
        for t in distinctive(it):
            if t not in KNOWN_FLAV and t.isalpha():
                freq[t] += 1
    newwords = [(t, c) for t, c in freq.most_common(12) if c >= 3]
    if newwords:
        R.append("\n**🏷️ NEW DISTINCTIVE WORDS** (frequent variant words not in veda — candidate flavours):")
        R.append("   " + " · ".join(f"`{t}`({c})" for t, c in newwords))

    if len(R) == 1:
        R.append("_no edge cases flagged — category looks clean._")
    out += R

path = os.path.join(SC.ROOT, "garuda-intel", "NEW_CATEGORY_REVIEW.md")
open(path, "w").write("\n".join(out))
print("\n".join(out))
print(f"\n→ wrote {os.path.relpath(path, SC.ROOT)}")

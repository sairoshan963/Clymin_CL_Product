#!/usr/bin/env python3
"""Part 2b helper — red-flag scan of the ID cards (find suspicious extractions to review)."""
import json, re, os
import subcategories as SC
sub = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
d = json.load(open(os.path.join(SC.out_dir(sub), "normalized.json")))

def name_size_ml(nm):
    m = re.search(r'(\d+(?:\.\d+)?)\s*(ml|l|ltr|litre|liter)\b', (nm or '').lower())
    if not m: return None
    v = float(m.group(1)); u = m.group(2)
    return v * 1000 if u in ('l', 'ltr', 'litre', 'liter') else v

def name_pack(nm):
    m = re.search(r'pack of (\d+)|(\d+)\s*[x×]\s*\d', (nm or '').lower())
    return int(m.group(1) or m.group(2)) if m else None

flags = []
for r in d:
    nm = r.get('name') or ''; q = r.get('qty_ml_or_g'); pc = r.get('pack_count'); b = r.get('norm_brand')
    ns = name_size_ml(nm); np_ = name_pack(nm)
    if not q:                              flags.append(('BLANK size', r))
    elif ns and abs(ns - q) > 1:           flags.append((f'SIZE mismatch (name~{int(ns)} vs {q})', r))
    elif not b:                            flags.append(('BLANK brand', r))
    elif np_ and pc and np_ != pc:         flags.append((f'PACK mismatch (name~{np_} vs {pc})', r))

print(f"red-flag scan [{sub}]: {len(flags)} suspicious of {len(d)} products\n")
for why, r in flags[:30]:
    nm = (r.get('name') or '')[:44]
    print(f"  FLAG {why:32} | {nm:44} -> {r.get('qty_ml_or_g')}ml x{r.get('pack_count')} [{r.get('norm_brand')}]")

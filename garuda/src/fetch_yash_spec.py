#!/usr/bin/env python3
"""
STEP 0 of building ANY use case: FETCH Yash's actual spec from his xlsx for THIS category.
Prints, per use case, Yash's 6 columns (Use case | How it works | Data needed | Brand impact |
Measurable impact | Target buyer). ALWAYS run this + read it BEFORE building — never assume.
Run: GARUDA_CATEGORY=biscuits python3 fetch_yash_spec.py            (all use cases for the category)
     GARUDA_CATEGORY=biscuits python3 fetch_yash_spec.py benchmark  (filter to one use case)
"""
import openpyxl, json, os, sys, textwrap
import subcategories as SC

CATEGORY = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
FILTER = sys.argv[1].lower() if len(sys.argv) > 1 else None
cfg = json.load(open(os.path.join(SC.ROOT, "garuda-veda", "usecase-config.json")))["categories"]
if CATEGORY not in cfg:
    raise SystemExit(f"'{CATEGORY}' not in usecase-config.json — add it (with its Yash sheet) first.")
sheet = cfg[CATEGORY]["yash_sheet"]

wb = openpyxl.load_workbook(os.path.join(SC.ROOT, "Q-Commerce Use Cases by Category.xlsx"), read_only=True, data_only=True)
if sheet not in wb.sheetnames:
    raise SystemExit(f"Yash sheet '{sheet}' not found. Sheets: {wb.sheetnames}")
ws = wb[sheet]

print(f"════════ YASH SPEC · {CATEGORY}  (sheet: '{sheet}') ════════")
print(f"  benchmark unit (config): ₹/{cfg[CATEGORY]['benchmark_unit']}\n")
hdr = None; n = 0
for row in ws.iter_rows(values_only=True):
    if row and row[0] and "use case" in str(row[0]).lower(): hdr = row; continue
    if row and row[0] and hdr:
        uc = str(row[0])
        if FILTER and FILTER not in uc.lower(): continue
        n += 1
        print(f"▶ {uc}")
        for h, v in zip(hdr[1:], row[1:]):
            if h and v: print(f"    {h}: {textwrap.fill(str(v), 92, subsequent_indent='      ')}")
        print()
print(f"  ({n} use cases shown) — READ these, build to THIS spec. Do NOT assume.")

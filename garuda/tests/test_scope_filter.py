#!/usr/bin/env python3
"""Regression: products AI-confirmed out-of-category (_scope.json) must NEVER appear in any use-case output.
Guards the scope-filter (uc_common.scope_excludes applied in load/load_all). Lesson: 2026-07-13 scope pass."""
import csv, glob, os, json

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
FAIL = 0
for scope_f in glob.glob(os.path.join(ROOT, "garuda-intel", "*", "_scope.json")):
    cat = os.path.basename(os.path.dirname(scope_f))
    excl = set(json.load(open(scope_f)).get("exclude_name_lower", {}).keys())
    if not excl:
        print(f"  ⚠️  {cat}: _scope.json empty — skip"); continue
    for f in glob.glob(os.path.join(ROOT, "garuda-intel", cat, "*.csv")):
        for r in csv.DictReader(open(f)):
            blob = " ".join(str(v).lower() for v in r.values())
            for name in excl:
                if name and name in blob:
                    FAIL += 1
                    print(f"  ❌ {cat}/{os.path.basename(f)}: out-of-scope '{name[:40]}' leaked into output")
    print(f"  ✅ {cat}: {len(excl)} scope-exclusions, none leaked into outputs")
print("=== ✅ SCOPE-FILTER TEST PASS ===" if not FAIL else f"=== ❌ {FAIL} leaks ===")
raise SystemExit(1 if FAIL else 0)

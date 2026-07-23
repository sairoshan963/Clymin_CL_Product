#!/usr/bin/env python3
"""
Garuda · RIVAL · regression test — STRICT FORM GATE (2026-07-22)

WHY THIS EXISTS
  Amul High Aroma (a TIN) was shown competing with a POUCH, a CARTON and BLANK-form products,
  because the old gate was SOFT (blocked only when BOTH forms were known and differed). Showing a
  wrong rival costs trust — "a wrong rival costs more than a missing one". Roshan's rule:
      if the form is NOT confirmed, do not mix it — hold it, show it separately.
  This test locks that rule so it can never regress, for ghee or any future form-critical shelf.

# COPIED FROM garuda/src/rival/stage4_map.py :: _core_match / is_rival / unconfirmed_counterpart
# on 2026-07-22 — resync if the original changes. (Rival tests must NOT import stage4_map: it has
#  import-time side effects that read/write the live output tree.)

Run:  python3 garuda/src/rival/tests/test_form_gate.py
"""
import csv, os

DELTA = 0.15  # ghee size-band (garuda-rival-veda/rival_config.json); this test is form-focused


def _core(a, b):
    """Every rule EXCEPT form (mirrors stage4_map._core_match)."""
    if a is b:
        return False
    if a["brand"].strip().lower() == b["brand"].strip().lower():
        return False
    if not a["type"] or a["type"] != b["type"]:
        return False
    if a["flavour"] != b["flavour"]:
        return False
    if a["tier"] != b["tier"]:
        return False
    if a["pack"] != b["pack"]:
        return False
    if not a["size"] or not b["size"]:
        return False
    return max(a["size"], b["size"]) / min(a["size"], b["size"]) <= 1 + DELTA   # SYMMETRIC (resync 2026-07-23)


def is_rival(a, b):
    """CONFIRMED rival: core match AND both forms known AND equal (strict form gate)."""
    if not _core(a, b):
        return False
    return bool((a["form"] or "").strip()) and (a["form"] or "").strip() == (b["form"] or "").strip()


def unconfirmed_counterpart(a, b):
    """Same slot on everything else, but a form is BLANK — can't confirm same form (held, not rival)."""
    if not _core(a, b):
        return False
    return not (a["form"] or "").strip() or not (b["form"] or "").strip()


def P(brand, form, **kw):
    d = dict(brand=brand, form=form, type="cow_ghee", flavour="plain", tier="regular", pack="1", size=1000.0)
    d.update(kw)
    return d


def test_truth_table():
    amul_tin = P("amul", "tin")
    assert is_rival(amul_tin, P("grb", "tin")),          "tin <-> tin MUST be rivals"
    assert not is_rival(amul_tin, P("daily good", "pouch")),  "tin != pouch (known-different form)"
    assert not is_rival(amul_tin, P("baidyanath", "carton")), "tin != carton"
    assert not is_rival(amul_tin, P("daily good", "")),  "tin != BLANK (strict: unconfirmed never mixed)"
    assert unconfirmed_counterpart(amul_tin, P("dg", "")),    "tin vs blank = held counterpart"
    assert not unconfirmed_counterpart(amul_tin, P("dg", "pouch")), "tin vs pouch = confirmed diff, not held"
    print("  ok test_truth_table")


def test_amul_regression():
    """The exact bug: Amul tin's rival list must contain ONLY the same-form tin (GRB), nothing else."""
    amul = P("amul", "tin")
    cands = [P("grb", "tin"), P("daily good", ""), P("baidyanath", "carton"), P("patanjali", "")]
    rivals = [c for c in cands if is_rival(amul, c)]
    assert len(rivals) == 1 and rivals[0]["brand"] == "grb", f"Amul tin must have exactly 1 rival (GRB tin), got {[r['brand'] for r in rivals]}"
    print("  ok test_amul_regression")


def test_blank_product_is_held_not_uncontested():
    """A product whose OWN form is blank can never be 'uncontested' (single must be earned)."""
    blank = P("daily good", "")
    others = [P("amul", "tin"), P("grb", "tin")]
    has_rival = any(is_rival(blank, o) for o in others)
    has_unconf = (not blank["form"]) or any(unconfirmed_counterpart(blank, o) for o in others)
    bucket = "matched" if has_rival else ("form-unconfirmed" if has_unconf else "uncontested")
    assert bucket == "form-unconfirmed", f"blank-form product must be HELD, got {bucket}"
    print("  ok test_blank_product_is_held_not_uncontested")


def test_live_output_no_blank_pairs():
    """Guard on the ACTUAL emitted output (if present): no matched pair may carry a blank/mismatched form."""
    here = os.path.dirname(os.path.abspath(__file__))
    mp = os.path.abspath(os.path.join(here, "..", "..", "..", "..",
                                      "garuda-rival-intel", "oil-ghee", "ghee", "rivals_matched.csv"))
    if not os.path.exists(mp):
        print("  (skip test_live_output_no_blank_pairs: no ghee output yet)")
        return
    bad = []
    for r in csv.DictReader(open(mp)):
        f, rf = (r.get("form") or "").strip(), (r.get("rival_form") or "").strip()
        if not f or not rf or f != rf:
            bad.append(f"{r['product_name'][:20]}[{f or 'BLANK'}] -> {r['rival_name'][:20]}[{rf or 'BLANK'}]")
    assert not bad, f"{len(bad)} matched pair(s) with blank/mismatched form in LIVE output:\n   " + "\n   ".join(bad[:5])
    print(f"  ok test_live_output_no_blank_pairs (0 blank/mismatched pairs)")


if __name__ == "__main__":
    test_truth_table()
    test_amul_regression()
    test_blank_product_is_held_not_uncontested()
    test_live_output_no_blank_pairs()
    print("✅ form-gate regression: all pass")

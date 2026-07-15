# 🎥 Screen-Share Demo — Local Setup & Checklist

> Goal: a rock-solid demo for Yash (and later CTO/CEO) that **won't break if wifi hiccups**.
> Rule: the core demo runs **fully offline**; internet-dependent bits are optional extras,
> pre-opened before the call.

---

## What's OFFLINE-safe (use these as the backbone) ✅

| Open this | Shows | Needs internet? |
|---|---|---|
| `garuda-idea/architecture_offline.html` | the 8 workflow diagrams (how it works) | ❌ No — self-contained |
| `garuda-intel/<subcat>/verified.csv` | the real matched golden products | ❌ No — opens in Excel/LibreOffice |
| `garuda-intel/<subcat>/usecases/*.csv` | the decisions (price gaps, OOS, share) | ❌ No |
| `garuda/tests/` → run `score_all.py` | live accuracy: 100% precision / 92.8% recall | ❌ No |

## What needs internet (nice-to-have, pre-open to be safe) 📶

| Open this | Shows | Note |
|---|---|---|
| `garuda-intel/VERIFY_HOME.html` | matched products **with real photos** | product images load from platform CDNs → **open it once before the call** so they cache |

---

## Demo-day checklist (do this 5 min before the call)

```
[ ] Open  garuda-idea/architecture_offline.html   → confirm diagrams render
[ ] Open  garuda-intel/soft-drinks/verified.csv   in LibreOffice/Excel
[ ] Open  garuda-intel/soft-drinks/usecases/uc1_price_comparison.csv
[ ] (if wifi ok) Open  garuda-intel/VERIFY_HOME.html  → let images load, keep tab open
[ ] Have a terminal ready:  python3 garuda/tests/score_all.py
```

## The flow to walk them through (5–7 min)

```
1. STORY   → architecture_offline.html
             "Three platforms, one golden product. Rules for scale, AI for accuracy."
             (scroll the 8 diagrams)

2. PROOF   → verified.csv  (or VERIFY_HOME.html if images loaded)
             "Here's it actually working — 574 matched products across 5 categories."

3. DECISIONS → usecases/uc1_price_comparison.csv
             "And here's what a brand manager buys: who's cheapest, by how much."

4. TRUST   → run score_all.py live
             "Measured: 100% precision — we never show a wrong match. Recall 92.8%, growing."

5. MOAT (if asked 'how did you build this?') → architecture diagram #6 (self-learning loop)
             "Every mistake becomes a permanent rule + test. It gets smarter every run."
```

## If something fails
- Diagrams won't open? → they're also in `ARCHITECTURE.md` (VS Code preview / GitHub).
- Images won't load in VERIFY_HOME? → wifi issue; fall back to the CSVs (offline, always work).
- Keep it simple: **architecture_offline.html + verified.csv are all you truly need.**

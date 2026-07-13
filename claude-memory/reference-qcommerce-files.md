---
name: reference-qcommerce-files
description: Source files and the 12 core use cases for the Q-Commerce CI project
metadata: 
  node_type: memory
  type: reference
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Files** (in /home/roshan/Music/ClyminCI_product/):
- `Q-Commerce Use Cases by Category.xlsx` — 31 sheets: INDEX + 29 category sheets + Note. Each category sheet has 6 columns: Use case | How it works | Data needed | Brand impact | Measurable impact (example) | Target buyer.
- `QCommerce_Learning_Conversation.md` — full transcript of the friendly learning session (Cold Drinks covered in depth).

**Read the .xlsx with:** `python3` + openpyxl (installed via `pip install --break-system-packages openpyxl`).

**29 categories** — biggest by brand count: Cleaning & Household (989), Kitchenware (527), Health & Pharma (518), Bath & Body (410). Smallest: Fruits & Vegetables (46), Pet Care (52), Puja Store (53), Fashion (75).

**12 CORE use cases (repeat in ~every category = 80% of everything):**
- UC1 Price benchmarking (per unit/litre/kg) — Category/Revenue mgr
- UC2 Cross-platform price parity — Pricing/Revenue mgr
- UC3 Repricing-speed tracking — Pricing/Revenue mgr
- UC4 Discount & offer depth tracking — Trade-marketing mgr
- UC5 Fake-discount (MRP inflation) detection — Pricing/Legal/Compliance
- UC6 Promo calendar detection — Trade-marketing mgr
- UC7 Share-of-shelf tracking — E-commerce/Key-accounts mgr
- UC8 Listing-position / visibility tracking — E-commerce/Growth mgr
- UC9 New-brand / new-SKU detection — Strategy/Competitive-intel
- UC10 Gap / white-space analysis — Strategy/Innovation
- UC11 Out-of-stock / availability tracking — Supply-chain + E-commerce
- UC12 Ratings & reviews tracking — Brand/Marketing head

**Note:** Cold Drinks sheet actually has 17 rows (adds: Platform coverage, Pack-size & format, Private-label threat, Seasonal assortment & price, Price-point integrity Rs5/10/20). Category-specific extras vary per sheet.

**Key term:** SKU = one specific version of a product (size/flavour/pack). It's the basic unit everything is tracked at.

Related: [[project-qcommerce-ci]]

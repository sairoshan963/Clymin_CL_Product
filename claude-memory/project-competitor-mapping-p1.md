---
name: project-competitor-mapping-p1
description: "P1 task from Yash (wrap by weekend of 2026-07-11/12) — for each brand/product find its FLAVOUR-LEVEL competitors, to tell clients \"your product (this flavour) competes with these\""
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**P1 TASK from Yash (call on 2026-07-10, wrap this WEEKEND):** build **competitor mapping**.

**What Yash wants:**
- For each BRAND → find its competitors.
- For each product's FLAVOUR → find the competitor products at the same flavour level.
- So we can tell a CLIENT: *"Your product [this flavour] — its competitors are these."*
  e.g. Coca-Cola Cola 750ml → competitors: Pepsi Cola, Thums Up Cola. · Sprite Lime → 7UP, Limca.

**How it's built (uses the normalize flavour tags):**
- Group products by (category · flavour · size-band); within a group, DIFFERENT brands = competitors.
- The Part-2 ID card `flavour`/`sugar`/`form` fields are exactly what makes this possible → so the normalizer work feeds directly into this.
- `narada-veda/data/competitor-sets.json` already exists (who-competes-with-whom scaffold) — build on it.

**Context / mood:** Yash wants the prototype WRAPPED this weekend — stop going deep on theory, DELIVER. Roshan is under time pressure. This competitor feature is the P1 deliverable. Ties to [[feedback-8020-agent-first]] (80% product) and the use-cases in [[reference-qcommerce-files]].

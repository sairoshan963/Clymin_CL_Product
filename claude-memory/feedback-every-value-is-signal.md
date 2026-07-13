---
name: feedback-every-value-is-signal
description: "CI's first law — every value is a signal; round for eyes not for data, show all real differences, no silent drops"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

In competitive intelligence the SMALL differences ARE the product — a ₹1 price gap, a 2% deeper discount, one out-of-stock day, one missing SKU. Losing them via rounding, truncation, or blank cells = deleting the thing we sell.

**Why:** Roshan caught a ₹18-vs-₹20 water showing "0%" (₹1–2 gaps rounded away on higher-priced items). He said: "every value plays a crucial information." Correct — this is CI's first law.

**How to apply:**
1. Round for EYES, never for DATA — store full precision, format only for display.
2. A difference that exists must be VISIBLE — show ₹ for cheap items, % for scale, BOTH when unsure (UC1 now has gap_rupees + gap_pct).
3. No silent drops — if a value is hidden/rounded/skipped, say why (see [[project-qcommerce-ci]] labeled empty boxes).

Locked as CONSTITUTION Principle #39 (project = source of truth). Builds on [[feedback-no-hardcodes-at-scale]] and [[feedback-mapping-accuracy-first]].

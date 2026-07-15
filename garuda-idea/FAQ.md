# ❓ Garuda — FAQ (answers to the common doubts)

> Rapid-fire answers to what people ask. For the full detail see `WORKFLOW_TABLE.md`,
> `MATCHING_ENGINE.md`, `STRATEGY.md`. For how we prove accuracy see `GOLDSET.md`.

---

**1. What does Garuda actually do?**
It takes the *same* product listed (and named) differently across Blinkit, Instamart & Zepto
and resolves it into **one verified "golden" product** — then turns that into decisions a brand
manager pays for (price gaps, discounts, out-of-stock, distribution white-space).

**2. Why is matching hard? Why not just match on the product name?**
Because names lie. "Coke Zero" = "Coca-Cola No Sugar" (same), but "Coke Zero" ≠ "Coke Cherry Zero"
(different) — a name-matcher gets both wrong. So we match on a **fingerprint** (brand + size +
pack + flavour) first; the name only adds confidence.

**3. How do you PROVE the accuracy — or is it just a claim?**
We measure against a **human answer key (gold set)** → precision & recall.
Today: **100% precision, 92.8% recall** (measured). See `GOLDSET.md`. Not "trust us" — a number.

**4. 100% precision but 92.8% recall — isn't recall low?**
By design. Precision-first: we **never show a wrong match**, so we hold back the uncertain ones
(that's the missing ~7%). A brand manager can't act on a wrong price; a held one is just "not yet."
Recall grows as we add signals (e.g. vision-AI on held pairs).

**5. Why don't you use the barcode (GTIN) — isn't that the gold standard?**
Because q-commerce platforms **don't publish barcodes** (we checked — Blinkit/Instamart/Zepto expose
none). Amazon/Google do; these don't. So barcode is off the table, and attributes + AI become the anchor.

**6. What happens when the data changes — new products, new prices next week?**
Just re-run. New products get matched & a permanent ID; new prices flow into the use-cases. The
**brain (veda) is cumulative** — it adds what's new, keeps what it knew, and **never forgets** a
brand/flavour it has seen. Day-100 is strictly smarter than day-1.

**7. Is it scalable — to millions of SKUs and more categories?**
Yes. **Blocking** (compare only within a size+pack bucket) keeps it count-independent, so it doesn't
blow up with volume. The pipeline is category-agnostic — proven end-to-end on 5 full categories
(45 subcategories); each new category reuses the same engine + the brand brain it already learned.

**8. What's the moat? Can't a competitor just copy the algorithm?**
The algorithm isn't the moat — CLIP/Claude/fuzzy-matching are available to everyone. The moat is
(a) our **proprietary labeled decision history** (every certify/reject in veda) and (b) the
**compounding knowledge** that grows daily. Time is on our side; a copier starts from zero.

**9. How is this better than DataWeave / Intelligence Node / etc.?**
On **rigor**: fingerprint-first (not fuzzy over-merge), precision-first hold-back (never show wrong),
a self-checking regression suite, full transparency, and a *measured* accuracy number. We're early
on data-breadth (freshness, locations) — but ahead on the matching brain itself.

**10. What happens when it makes a mistake?**
Two safety nets: uncertain matches are **held back** (not shown), and every caught mistake becomes a
**permanent rule + an automated regression test** — so it's never repeated. 17 tests must pass before
anything ships (they even caught a real one on the first run).

**11. Does it need the internet / live scraping to run?**
No. It works entirely on the **data provided** (closed system) — scraping is a separate team's job.
The engine, brain, and outputs all run locally and offline.

**12. What's the tech stack?**
Python for the engine (rules = scale), foundation-model AI for the verify layer (accuracy). Knowledge
lives as data/markdown in `garuda-veda`. Deliberately simple and portable; the dashboard/API layer is
next.

**13. Who does what?**
Data scraping = the data team (Akash). Engine, brain, mapping, accuracy = Roshan (with AI). Review &
priorities = Yash / leadership. Garuda is built + orchestrated by one person + AI.

**14. What are the current limitations (honestly)?**
One data snapshot (one day, one pincode) → no time-trends or location use-cases yet; no image/vision
signal yet; delivery is CSV + HTML (no dashboard/alerts). All are data-breadth / packaging gaps — not
the matching brain. See `STRATEGY.md`.

**15. What's next?**
(1) grow the gold set → firm up recall; (2) build the insights dashboard; (3) vision-AI on held pairs
to lift recall; (4) ask the data team for daily + multi-location pulls to unlock trends & geography;
(5) add more categories.

**16. Why the name "Garuda"?**
Garuda is the mythological messenger who gathers and carries information everywhere — fitting for a
competitive-intelligence engine.

---

> **One line:** many messy listings in → one verified golden product out. Rules for scale, AI for
> accuracy, held-back-when-unsure, learns from every correction, checks itself — and it's *measured*.

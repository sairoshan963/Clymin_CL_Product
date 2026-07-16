# Doc 3 — How We Match Products Across Apps (the Mapping Logic)

*Stage 3 of 3 · (Doc 1) Collect → (Doc 2) Normalize → Match*

This is the core of the engine. Everything else depends on it being right: if we wrongly say two listings are the same product, every comparison after it is wrong.

**Goal:** take the clean attributes from Doc 1–2 and decide — is this listing on Blinkit the *same real product* as this listing on Zepto?

**Example:** Coke 750ml on Blinkit + Coke 750ml on Zepto → recognised as the same product → now they can be compared.

---

## Step 0 — Bucketing (the speed trick, before any matching)
Comparing every product against every other product is wasteful — a cola would get checked against water, juice, energy drinks, everything. With thousands of products that's millions of pointless comparisons.

So first we drop products into **buckets** — only products that *could* be the same land together (same shelf, same rough size band). A cola only ever gets compared with other colas of the same size, never with water.

**Why it matters:** it cuts the work massively (from "everything vs everything" to "only plausible pairs"), so the engine stays fast and cheap as we scale to more products, more categories and more cities. The 7 gates below only run *inside* a bucket.

---

## Step 1 — The 7 gates (the checklist)
For two listings to even be considered the same product, they go through 7 checks. **Gates 1–6 must all agree.** Gate 7 is special (explained below).

| # | Gate | Must agree on | Example of a fail |
|---|---|---|---|
| 1 | **Size** | same volume | 330ml vs 750ml → not same |
| 2 | **Pack** | same pack count | single vs pack-of-6 → not same |
| 3 | **Brand** | same brand | Coke vs Pepsi → not same |
| 4 | **Flavour + sugar** | same flavour & sugar type | cola vs lemon; peri-peri vs tikka; Coke vs Coke Zero → not same |
| 5 | **Add-in** | same add-on | plain vs "with masala" → not same |
| 6 | **Name** | name looks close enough | totally different titles → doubt |
| 7 | **Price** | *(not a pass/fail gate — a tripwire)* | see below |

**Rule: if any of gates 1–6 fails, we do NOT match them.** The product stays on its own. We would rather miss a match than make a wrong one.

**How Gate 4 knows the flavour (data-driven, not a fixed list).** Two same-brand, same-size products are different if **each name carries a distinctive word the other lacks** — a product's "distinctive" words are the *rare* ones in that category (its flavour/variant), while common format words (nachos, chips, coffee) are ignored. This is learned from the data itself, so the gate catches flavours we never pre-listed (peri-peri, tikka, hazelnut, vietnamese…) without a hand-maintained vocabulary. Spelling/word-order variants ("krackjack" ≈ "krack jack") are treated as the *same* word, and a **percentage spec** ("55% cocoa", "70:30 coffee:chicory") is a distinguishing variant — 55% ≠ 70% are different products, while a constant "100%" is ignored as non-distinguishing.

---

## Step 2 — The price gap (Gate 7, the tripwire)
Gate 7 doesn't decide "same or not". It's a **suspicion alarm.**

- If two listings pass gates 1–6 but their **selling prices differ hugely (≥35%)**, that's odd for the same product → we **pause it and hold** for a closer look instead of trusting it blindly.
- A big price gap often means we got something wrong (e.g. one is secretly a different size or a multipack) — the alarm catches that.

So: gates 1–6 = "are they the same?"; gate 7 = "if the price looks too strange, don't trust it yet."

---

## Step 3 — The two AI judges (a second opinion)
Even after all gates pass, we don't show the match blindly. Two independent AI judges look at the pair:

- **Judge A — the neutral judge:** "Looking fairly, are these the same product?"
- **Judge B — the skeptic:** "Try to prove these are DIFFERENT products."

**We only confirm the match if BOTH judges agree it's the same.** If they disagree, it's held.
Two judges with opposite mindsets means a wrong match has to fool *both* — much harder than fooling one.

**Bonus clue they use:** if both listings show the **same printed price (MRP)**, that's strong evidence they're the same product (the sticker price is set by the maker, not the app).

### How a judge actually decides — real cases
| Case | Judge A (neutral) | Judge B (skeptic) | Outcome |
|---|---|---|---|
| Coke 750ml vs Coke 750ml, same MRP | same | can't find a difference → same | ✅ **Matched** |
| Sprite 750ml vs 7UP 750ml (both lemon-lime) | different brand → not same | different → not same | ❌ **Not matched (single)** |
| Red Bull 4-pack vs Red Bull 12-pack | looks same drink | pack counts differ → different | ⚠️ **Held** (judges disagree) |
| Same drink but prices ₹40 vs ₹90 | maybe same | price gap too weird → unsure | ⚠️ **Held** (price tripwire + doubt) |

---

## Step 4 — The 3-check gate (for the doubtful/held pile only)
The held pile (price-gap holds, judge disagreements) isn't left to rot. Each held pair gets a **3-check gate**, and it must pass **all three** to be recovered as a match:

1. **AI check** — an agent re-examines the pair in detail.
2. **Web check** — confirm a fact if needed (e.g. does this brand make both sizes?). *Check only — never pulls in a price.*
3. **Picture-to-picture** — compare the two product photos. Same product on the packaging? Different?

**All 3 pass → recovered to Matched. Any one fails → sent to Single (stands alone).** Genuinely can't tell (e.g. photo can't show pack count) → **stays Held.**

This is how we safely rescue real matches the gates were too strict on, without letting wrong ones sneak through.

---

## The three buckets (where every product ends up)
| Bucket | Meaning |
|---|---|
| **Matched** | passed the gates + both judges agree (or recovered by the 3 checks) → compared across apps |
| **Single** | only on one app, or failed a gate/check → stands alone |
| **Held** | still doubtful after everything → parked, never shown |

**Holding is deliberate, not a failure.** A wrong match misleads the client; a held one just waits for better evidence. We protect trust first.

Once matched, those listings become **one product** in our system — that's what lets us track and compare it across apps, locations and time.

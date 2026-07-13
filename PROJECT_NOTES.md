# ClyminCI — Q-Commerce Competitive Intelligence Product

> Project notes & knowledge base. Plain-English, report-ready.
> Owner: Roshan · Reports to: Yash · Started: ~2026-07-06 · Status: Day 1, learning phase

---

## 1. What we are building (one line)

A **Competitive Intelligence product** that tracks competitors for FMCG brands across India's quick-commerce platforms — **Blinkit, Instamart, Zepto** — and turns that data into insights that help brands make/save money.

## 2. The business

- **Customers = FMCG brands** — ~**5,000+ brands** across 29 categories (from the use-case sheet). This is our market.
- **Model = B2B SaaS** — we build the product, pitch it to brands, they pay for the insights.
- **Value = "helps them beat rivals"** — better pricing, catch out-of-stock, spot new competitors, plan promos. If it helps them make/save money → they pay.
- **Filter for every feature idea:** *"Will a brand pay for this because it clearly helps them make or save money?"*

## 3. Our scope (what's ours vs not)

| Part | Owner |
|---|---|
| Scraping data from Blinkit/Instamart/Zepto | **Another team** (NOT us) |
| Storing data, building insights, dashboards, alerts | **Us** (Roshan's team) |

We build the **brain** (logic that answers each use case) and the **face** (dashboards + alerts brands look at). We treat the scraped data as a given input.

## 4. The data & the use cases

Everything is tracked at **SKU** level (SKU = one specific version of a product — size/flavour/pack). Model: **Brand vs Brand, on 3 platforms, tracked by SKU, every day.** No retailer in the picture.

Data fields (from the sheet): brand · SKU · pack size · selling price · MRP · rating · stock · listing position · platform · date.

### The 12 core use cases (repeat across ~every category = 80% of everything)

| # | Use case | In one line | Who buys it |
|---|---|---|---|
| UC1 | Price benchmarking (per litre/kg/unit) | Am I priced right vs rivals? | Category / Revenue Mgr |
| UC2 | Cross-platform price parity | Same price on all 3 apps? | Pricing / Revenue Mgr |
| UC3 | Repricing-speed tracking | React fast when a price changes | Pricing / Revenue Mgr |
| UC4 | Discount & offer depth | How deep do rivals discount? | Trade Marketing Mgr |
| UC5 | Fake-discount (MRP inflation) detection | Is the discount even real? | Pricing / Legal / Compliance |
| UC6 | Promo calendar detection | When do rivals run offers? | Trade Marketing Mgr |
| UC7 | Share-of-shelf tracking | How many SKUs do I own vs rivals? | E-commerce / Key-Accounts Mgr |
| UC8 | Listing-position / visibility | Am I on page 1 or page 5? | E-commerce / Growth Mgr |
| UC9 | New-brand / new-SKU detection | Who just entered my category? | Strategy / Intel team |
| UC10 | Gap / white-space analysis | Where are the empty market spots? | Strategy / Innovation |
| UC11 | Out-of-stock / availability | My OOS = emergency, rival OOS = opportunity | Supply-chain + E-commerce |
| UC12 | Ratings & reviews tracking | Who wins on trust & reviews? | Brand / Marketing Head |

Categories also have a few **unique** extra use cases on top (e.g. Cold Drinks adds price-point integrity ₹5/₹10/₹20, pack-size, seasonal, platform coverage, private-label threat).

### Use cases → Features (rough grouping)

Many use cases club into ONE feature:
- 💰 **Pricing Intelligence** → UC1–UC5
- 📅 **Promo Planner** → UC6
- 📊 **Shelf & Visibility** → UC7, UC8
- 🚨 **Smart Alerts** → UC9, UC11, UC12, UC10

One product, multiple **role-based dashboards** (like Swiggy: one app, different views for customer vs restaurant).

## 5. How we work (Yash's rules)

- **80% effort = PRODUCT** (what helps the 5,000 brands), **20% = code** — and even that 20% is done **WITH AI agents**, not by hand.
- **Solo build** — Roshan builds this alone → must minimize manual code-looking → maximize agent orchestration.
- **Workflow:** Yash gives inputs → Roshan builds (with agents) → Yash verifies outputs. Keep work report-ready.
- **Evolving product** — concepts & insights will keep changing as we learn from clients. Nothing is locked; re-work is normal, not failure.
- **Reference repos are READ-ONLY** — the Trippy/brahma repos are for learning agent orchestration only. Never modify them.

## 6. What we learned from the brahma reference repos (the "training ground")

brahma = a conversational workspace that sits *above* code; you talk in plain English, it routes to specialist agents. Key reusable lessons for building solo with agents:

- **Do less, delegate more** — v1 (20 agents, human drives every step) evolved to v2 (human just thinks, agents execute, Jira = handoff).
- **Agent-file template**: Model → Purpose → Pre-Reads → Instructions → Validation → Output → Rules.
- **Build pipeline** (sequential): scope → spec → design → schema → database → backend → frontend → integration → test → review → ship.
- **Trust agent output without reading every line** via 3 mechanisms:
  1. Post-build validation (tsc + eslint + ALL tests) after every code agent.
  2. **Fix loops capped at 3 tries**, then escalate to human (no infinite loops).
  3. Verifier agents **report & halt, never secretly fix** — "agents generate, humans validate."
- **Grounding**: one canonical foundation doc, append-only decision log, templates that bake in conventions, inventories auto-generated from code.
- **Golden line:** *"The agent is a helper, not a verifier. It produces evidence; the human owns the sign-off."*

(Full detail saved in Claude's memory: `knowledge-brahma-agent-orchestration.md`.)

## 7. Yash's direction & status

**✅ Yash input (2026-07-07):** *"Check with Akash — they've scraped Bangalore location data across Blinkit, Zepto and Instamart. For now, use that data to build the mapping engine and apply the use-cases."*

- **Confirmed task / first deliverable:** build the **mapping engine** + **apply the use-cases** on the Bangalore data.
- **Data owner = Akash** (data team). The `Blinkit_/Instamart_/zepto_ 560001` folders in the repo are (likely) that data — confirm with Akash it's the right/complete set.
- **Data is raw scraped** (Blinkit JSON, Instamart JSON, Zepto HTML) → we extract clean products, then map. Extraction + mapping = our job.

Still open (minor): which categories/use-cases to prioritize first; first target brand/user; tech stack & code style (decide later).

**Data we need from Akash to unlock more use-cases:**
- Current data = ONE snapshot only (pincode 560001, date 2026-06-29). Enough for cross-platform price benchmarking; NOT enough for time or location use-cases.
- **Multiple DAYS of data** (daily scrapes) → unlocks repricing-speed, promo-calendar, price trends, OOS-frequency (all impossible from one snapshot).
- **Multiple PINCODES** → unlocks hyperlocal pricing/coverage.
- Garuda is already prepared for both (stable CLY ids link products across days; pincode is a field) — just needs the data to arrive.

## 8. Competitor / market study (who does this in India — learn from them)

Two tiers: established giants (broad e-commerce) + q-commerce-native newcomers (built for Blinkit/Zepto/Instamart).

| Company | What they are | Why it matters to us |
|---|---|---|
| **DataWeave** (Bangalore, ~$28M raised) | The OG — Pricing Intelligence + Digital Shelf Analytics, global. Clients: Adidas, Costco, Pernod Ricard. Founders Karthik Bettadapura & Vikranth Ramanolla. | The mature blueprint — full product shape done right. |
| **GobbleCube** ⭐ (founded 2022, ~$20M raised) | Q-commerce NATIVE. Founded by 3 **ex-Blinkit** execs. 400+ brands incl. 45 big FMCG (HUL, ITC, Godrej, Nivea, L'Oréal, Hershey's). 10× revenue growth in a year. | **Closest to what we build** — same market, moment, customers. Study hardest. |
| **Intelligence Node** (Mumbai-origin, now IPG-owned) | Patented ~99% product-matching, enterprise, real-time. Clients: Unilever, Nestlé, Kroger, Tesco. | Shows the data-quality moat: accurate product matching is the hard, valuable part. |

Also active (smaller q-commerce trackers): MetricsCart, Paxcom, Nova9, GobbleCube, Actowiz, SellerApp.

### Deep dive: GobbleCube (the one to model)
- **Positioning (key lesson):** They don't sell "we scrape Blinkit data." They sell *"a copilot that finds your revenue leaks, demand gaps, and high-growth micro-markets."* → **Sell the DECISION, not the data.**
- **Model:** scraped data → AI layer (finds leaks/gaps/micro-markets) → an "operating system" for the brand (visibility + pricing + marketing + supply-chain) → brand teams act → measurable sales lift.

### Lessons for planning OUR product
1. **Sell decisions, not data** — "you're losing ₹X here, do this" beats a table of prices. (Our "measurable impact" columns = this ammo.)
2. **Insider/edge wins** — data team owns collection, so WE go deep on insight quality.
3. **Land the big FMCG whales** (HUL/ITC-type) before chasing all 5,000 small brands. Enterprise-first.
4. **Product matching is the moat** — matching "my SKU" to the right rival SKU accurately is the hard, valuable part.
5. **Q-commerce-native is a real wedge** — go narrow & deep on Blinkit/Zepto/Instamart first; the broad giants leave that gap.
6. **Lead with pricing + availability** — every player leads here; it's the clearest "money now" story. (Matches our MVP instinct.)

**One-liner:** *The winners sell "here's the money you're leaving on the table + what to do," not "competitor data." Be a copilot, not a spreadsheet.*

## 9. Files in this project

- `Q-Commerce Use Cases by Category.xlsx` — the use-case sheet (31 sheets: INDEX + 29 categories + Note)
- `QCommerce_Learning_Conversation.md` — full learning transcript
- `PROJECT_NOTES.md` — this file
- `MAPPING.md` — deep dive on product mapping (the core problem): the always-on mapping engine design, agent-fleet plan, phased crawl→walk→run, competitor methods
- `garuda/` — the mapping engine (8 agents, knowledge, tests). Start with `garuda/CONSTITUTION.md` (all governing principles) and `garuda/AGENTS.md`.
- `garuda-intel/` — all generated results & reports (Phase 1 soft-drinks done)
- `Trippyin/` — 🚫 read-only reference repos (brahma etc.)

---

*This is a living document — update it as Yash's inputs arrive and our understanding grows.*

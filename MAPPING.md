# Product Mapping — The Core Problem to Crack

> The heart of the ClyminCI Q-Commerce Competitive Intelligence product.
> Everything we've figured out about mapping, in one place. Plain-English.
> Owner: Roshan · Status: design/learning phase (Day 1)

---

## 1. What mapping is (in one line)

**Mapping = teaching the system "this product = that product"** across platforms and across rivals — even when every platform calls the same product a different name.

> Simple story: the same friend shows up on 3 apps with 3 nicknames — Blinkit calls him "Thums Up 750ml PET", Zepto "Thumsup 0.75L", Instamart "Thums-Up 750 ML". To a computer these look like 3 different things. Mapping teaches it they're the SAME guy.

## 2. Why it's the crucial nut (not just a feature)

- It's the **FOUNDATION** — every use case (price benchmarking, parity, out-of-stock, share of shelf…) sits on top of correct mapping.
- **Garbage in = garbage out** — if a match is wrong, every insight is a lie (e.g. comparing a 750ml to a 600ml and telling a brand "you're ₹6 costlier").
- It's the **real MOAT** — anyone can draw dashboards; matching millions of messy SKUs accurately is the hard, defensible part. (Intelligence Node brags "99% accuracy"; DataWeave's edge is 8 years of accumulated corrections.)

**Lock 🔒:** *Mapping is the spine — if "this = that" is wrong, every insight is wrong. Nail matching first; accuracy becomes the moat.*

## 3. Two kinds of mapping

1. **Same product across platforms** — Blinkit "Thums Up 750ml" = Zepto "Thumsup 0.75L" = Instamart "Thums-Up 750ML". → enables cross-platform price parity, etc.
2. **Your product vs a rival product** — Thums Up 750ml ↔ Pepsi 750ml (different product, same "shelf"/segment). → enables price benchmarking vs competitors.

## 4. How the competitors actually do it

**DataWeave — published 4-stage process:**
1. **Organize** — collect tens of millions of products, sort into category → subcategory → attributes (so you only compare within the same shelf).
2. **AI matches (two senses):** reads the NAME with language models (BERT/ELMO/Transformers), sees the IMAGE with vision models (ResNet/Inception/VGG, background removed).
3. **Human-in-the-loop QA** — specialists check LOW-confidence matches, confirm, and feed the answer back → "self-improving feedback loop that performs better over time."
4. **Result:** accuracy "usually over 95%", built over ~8 years.

**Intelligence Node:** same core idea, competes on being fastest + most accurate — claims **99% matching accuracy**, PATENTED, real-time (~10s refresh), 1B+ products / 130k+ brands / 100+ languages.

**Common recipe:** sort into same shelf → AI reads name → AI sees image → check attributes (brand/size/pack) → confident = auto-match, unsure = human checks → every human fix trains the AI.

**Lock 🔒:** *Every competitor = AI does the mass + human resolves the doubtful + the system learns forever. Human-in-the-loop is what gets them 90% → 95–99%.*

## 5. How the "AI reads name / sees image" works (the trick)

Turn each product into "coordinates on an invisible map" (an **embedding**) from its name + image + attributes. Similar products sit close together as neighbors. "Close on the map = same product or a rival." This is called **entity resolution**.

## 6. Relation to other "mappings"

- **Data mapping** (a real, common software job — Data/Business Analyst deciding "cust_nm = customer_name" when systems connect) → **close cousin.** Product mapping = "data mapping on steroids": same idea ("this = that"), but messy real products, millions, automated.
- **Google Maps** (places on Earth) → different meaning of "map", only a loose cousin — BUT Google also matches duplicate places (same entity-resolution idea), and our engine literally uses a map-like coordinate space.

## 7. Who normally builds it (roles) → and our solo+agent version

| Role (normal company) | Job | Can an agent do it? |
|---|---|---|
| Data Engineer | clean & organize data | ✅ mostly (agent writes code, we review) |
| ML Engineer / Data Scientist | the matching models | ✅ use off-the-shelf models, agent wires |
| Backend Engineer | run it fast at scale | ✅ agent builds, we approve |
| QA Specialist / Annotator | check uncertain matches | ⚠️ agent checks easy; human judges the weird |
| Product Manager | the rules & priorities | ❌ THIS IS ROSHAN |

**Solo reality:** the 5 roles collapse to 2 — agents do the 3 engineering roles; Roshan keeps **PM (set the rules)** + **final judge (hard matches)**. That's the 80/20 model.

## 8. Agent vs Model — the decision

Not either/or. Use each where it's strong:
- **Cheap model (embeddings)** → handles the millions, fast + cheap.
- **AI agent** → judges the tricky/weird cases (the grey zone).
- **Human** → resolves the rare cases the agent is still unsure about → trains the system.
- You do NOT build a model from scratch — mostly plug in pre-trained embedding models.

## 9. THE GOAL (Roshan's framing)

- Data is NOT our problem (other team supplies it).
- The hard nut = **product mapping**.
- System must be **count-independent** — work the same for 100 or 10 crore products.
- Runs **24/7 with near-ZERO manual work** — full automation is the dream.
- **Priority order: ACCURACY first. Cost & time later.**

## 10. The Always-On Mapping Engine (our core design)

```
 NEW/UPDATED product arrives  → AUTO-TRIGGERS the engine (no human)
   ① NORMALIZE  clean name, standardize size, extract brand/pack/flavour
   ② BLOCK      compare only within same bucket (category+brand+size)  🔑
   ③ SCORE      name-match + image-match + attribute-match = confidence%
   ④ DECIDE     >90% → auto-MATCH ✅ · <50% → auto-REJECT ❌
                grey 50-90% → AI AGENT judges → (rare) human queue
   ⑤ LEARN      every decision saved → thresholds tighten → manual → 0
   ⑥ MONITOR    track accuracy 24/7, alert if it drops
```

**Two tricks that make the goal possible:**
- **BLOCKING = count-independence.** Never compare everything-to-everything (explodes). Each product only competes with its tiny relevant bucket → work per product stays FLAT no matter the total count.
- **INCREMENTAL + EVENT-DRIVEN = 24/7, no human.** Don't re-match everything daily; when a product is new/changed, match just that one. Data arriving is the trigger. Engine runs itself forever.
- **SELF-LEARNING loop = manual work shrinks over time** (not a fixed cost).

## 11. The Agent-Fleet idea (Roshan's) + refinement

**Roshan's idea:** replace the human reviewer with a smart agent; spin up "Y" agents based on batch size (if a human does X products, use Y agents for the batches). → **Right instinct: a fleet of agent-workers, auto-scaled to volume.**

**Refinement (for cost/scale, add LATER):** put a **cheap filter in front** so agents only judge the hard ~10% (grey zone), not every product. Then size the agent fleet to the GREY-ZONE queue, not the total.
- Accuracy: same (agents still judge the hard ones).
- Cost/speed/scale: much better (90% handled free & instant).

**Sequencing decision 🔒:** *Phase 1 = ACCURACY first — let the agent judge everything while data is small (cost is tiny). Add the filter later purely as a cost/speed upgrade; it never lowers accuracy.*

## 12. Phased plan (crawl → walk → run)

- **CRAWL (low data):** 1 category (Cold Drinks), 2 platforms, ~200–300 products. Simple normalize + agent judges. Roshan eyeballs every match. Goal: prove ~90%+ correct. Deliverable: a trusted matched list for Yash.
- **WALK:** 3–4 categories, all 3 platforms, few thousand SKUs. Add text embeddings; agent handles low-confidence; build a simple approve/reject review screen; manual checking drops.
- **RUN:** all categories/platforms, lakhs of SKUs, daily. Cheap models do the mass + agent on tricky 5–10% + accuracy monitoring + self-learning loop.

**Lock 🔒:** *Match a small slice first, verify by hand to prove it's right, THEN add models and scale. Never scale a recipe you haven't tasted.*

## 13. What real platform data looks like (the mess we solve)

Same Thums Up 750ml across platforms:
- Blinkit: name "Thums Up Soft Drink 750 ml", brand "Thums Up", pack "750 ml", mrp 45 / price 40
- Zepto: name "Thumsup PET Bottle - 750ml", brand "Coca-Cola" (⚠️ different label), pack "0.75 L" (⚠️ different unit), price 38
- Instamart: name "Thums-Up 750ML Bottle", pack "750ML" (⚠️ formatting), price 42

Engine collapses these 3 messy records → **1 master product "Thums Up 750ml"** with prices {Blinkit ₹40, Zepto ₹38, Instamart ₹42} → now every use case works.

*(This example is illustrative — we don't have the real feed yet.)*

## 14. Open questions for Yash (about mapping)

1. Does the data team hand us **already-matched** products, or **raw unmatched** data? (Huge scope difference — if raw, matching is a core part of OUR build.)
2. Who **owns** product matching — us or the data team?
3. Can we get a **small real data sample** (even ~100 rows) to design the mapping for real?

---

*Living document — update as we learn and as Yash's inputs arrive.*

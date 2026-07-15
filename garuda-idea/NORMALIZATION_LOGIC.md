# Doc 2 — How We Normalize Each Attribute (Cold Drinks & Juices)

*Stage 2 of 3 · (Doc 1) Collect → Normalize → (Doc 3) Match*

The apps write products differently. For each attribute from Doc 1, this is how we turn the raw text into one clean, comparable value.

**Example title:** *"Thums Up Soft Drink 750 Ml Pet Bottle"*

---

### Brand
- **Raw:** "Thums Up Soft Drink", "ThumsUp", "THUMS-UP"
- **Logic:** strip filler words ("Soft Drink"), fix spacing/case, map known spellings to one standard name.
- **Result:** `thums up`

### Volume (size)
- **Raw:** "750 Ml", "0.75 L", "1L", "250ml"
- **Logic:** find the number + unit, convert everything to millilitres.
- **Result:** `750`

### Pack count
- **Raw:** "Pack of 6", "6 x 300ml", (nothing)
- **Logic:** find the multiplier; if none, it's a single.
- **Result:** `6` (or `1`)

### Flavour
- **Raw:** somewhere in the title ("Masala", "Lemon", "Cola")
- **Logic:** match the title against our known-flavours list.
- **Result:** `cola`

### Sugar type
- **Raw:** "Diet", "Zero", "No Sugar", "Lite" (or nothing)
- **Logic:** detect the sugar word; if none, treat as regular.
- **Result:** `regular`

### Add-in
- **Raw:** "with Masala", "+ Probiotic", "with Malai"
- **Logic:** detect known add-on words.
- **Result:** (none)

### Form
- **Raw:** "Pet Bottle", "Can", "Tetra Pack", "Pouch"
- **Logic:** detect the pack-format word.
- **Result:** `bottle`

### Product type (segment)
- **Logic:** decided from brand + flavour + shelf (e.g. Thums Up + cola + soft-drinks → cola).
- **Result:** `cola`

---

### When a rule can't decide
1. **Rules handle most products.**
2. If a title is unclear → **AI reads it** and fills the gap.
3. If still unclear → **check the web** to confirm a fact (never to pull in numbers).
4. If still unsure → **leave it blank and flag it** — we never guess.

---

### What kinds of cases we handle
| Case type | Example | Who solves it |
|---|---|---|
| Clean, standard title | "Coca-Cola 750ml Bottle" | Rules |
| Flavour hidden in marketing words | "Sting Blue Current" (Blue Current = the flavour) | AI |
| New / odd wording not in our lists | "Coolberg Malt Non-Alcoholic Beer" ("malt" unknown) | AI |
| Brand vs product name confusion | "Real Activ Coconut Water" (brand = Real or Real Activ?) | AI |
| Need to confirm a fact | "is Sprite a lemon-lime?" | Web (check only) |
| Genuinely unclear | broken / missing info | Leave blank + flag |

---

### A worked example (the hybrid in action)
**Title:** *"Sting Blue Current 250ml Can"*

| Attribute | Value | Solved by |
|---|---|---|
| Brand | Sting | Rule (known brand) |
| Volume | 250 ml | Rule (number + unit) |
| Pack count | 1 | Rule (no multiplier) |
| Form | can | Rule (format word) |
| Sugar type | regular | Rule (no sugar word) |
| **Flavour** | **blue-current** | **AI** — "Blue Current" isn't a plain flavour word; the rule found nothing, so AI read the title and recognised it as the flavour |
| Product type | energy-drink | Rule (brand + shelf) |

**The point:** rules did 6 of the 7 fields instantly; AI was only pulled in for the one field they couldn't crack. That's the hybrid — rules for the bulk, AI for the hard corner.

---

### The lists the rules check against
The rules aren't magic — they check the title against **known lists** we maintain for this category:
- known **brands** (Coca-Cola, Thums Up, Sting, Real…)
- known **flavours** (cola, lemon, orange, mango… ~50 today)
- **sugar words** (diet, zero, lite, no-sugar)
- **add-in words** (masala, probiotic, malai…)
- **form words** (bottle, can, tetra, pouch)

If a word is on the list, the rule catches it instantly. If it isn't, that's when AI or web steps in.

### The engine gets smarter over time
When AI works out a new one — say it recognises "Blue Current" as a flavour — **we add it to the list.**
Next time that product (or any product with that flavour) shows up, the **rule** catches it — no AI needed.

So AI usage **shrinks** as the lists grow. The more products we see, the more the cheap, instant rules handle, and the less we lean on AI. The engine compounds.

### Cold start → Day 100 (why it gets cheaper as we grow)
On a fresh start the lists are **empty** — the rules don't even know "Thums Up" is a brand yet. So it works AI-first at the beginning and flips over time:

| | Lists | Who does the work | AI cost |
|---|---|---|---|
| **Day 1** | empty | AI reads almost everything | **high** |
| **Day 30** | filling up | rules catch the common stuff, AI for the rest | medium |
| **Day 100** | rich | rules catch almost everything, AI only for brand-new products | **low** |

The loop: **AI proposes** a new value ("Thums Up is a brand") → we **confirm it** (a quick check / web) so a wrong guess never poisons the list → we **save it** → the **rule** owns it from then on.

**The takeaway:** every product AI figures out once becomes a permanent rule. So our per-product cost **falls as we scale** — the opposite of a system that gets more expensive with more data.

### Same process for every app
The exact same normalization runs on Blinkit, Instamart and Zepto. That's the whole point — a product from any app ends up in the identical clean shape, so they can be compared and matched fairly.

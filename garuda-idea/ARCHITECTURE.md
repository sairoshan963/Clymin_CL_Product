# 🧭 How Garuda Works — Architecture & Flow

> Garuda is a **Q-Commerce Competitive-Intelligence mapping engine**: it takes the *same*
> product listed differently across Blinkit, Instamart & Zepto and resolves it into **one
> verified "golden" product**, then turns that into decisions (price gaps, out-of-stock,
> white-space).
>
> **Measured today:** 5 categories · 45 subcats · 574 certified matches · **100% precision · 92.8% recall** (accuracy graded on the cold-drinks gold set — 14 subcats).
>
> _Diagrams render automatically on GitHub._

---

## 1. The big idea (30-second version)


```mermaid
flowchart LR
  A["Blinkit<br/>'Coca-Cola Zero Sugar Soft Drink'"] --> G
  B["Instamart<br/>'Coca-Cola Zero Soft drink Pet Bottle'"] --> G
  C["Zepto<br/>'Coca-Cola Zero Sugar, Low-Calorie'"] --> G
  G["🥤 GOLDEN PRODUCT<br/><b>Coca-Cola Zero Sugar · 750 ml</b><br/>id: CLY0000144"]
  classDef plat fill:#e3f2fd,stroke:#1565c0,color:#0d47a1;
  classDef gold fill:#fff8e1,stroke:#f9a825,color:#e65100,font-weight:bold;
  class A,B,C plat;
  class G gold;
```

---

## 2. The five homes (where everything lives)


```mermaid
flowchart LR
  subgraph IN["📥 garuda-data — INPUT"]
    RAW["Raw scrapes (READ-ONLY)<br/>Blinkit · Instamart · Zepto<br/><i>local only, not in git</i>"]
  end
  subgraph ENG["⚙️ garuda — ENGINE"]
    PIPE["The 8-stage pipeline<br/>(Python code)"]
  end
  subgraph VEDA["🧠 garuda-veda — KNOWLEDGE (brain)"]
    K["brands · flavours · sizes<br/>rules · aliases · precedents<br/><i>cumulative, never forgets</i>"]
  end
  subgraph OUT["📤 garuda-intel — OUTPUT"]
    O["verified.csv · use-cases<br/>golden products + images"]
  end
  subgraph IDEA["💡 garuda-idea — THE STORY"]
    ID["diagrams · strategy · pitch<br/><i>for humans (Yash / CTO / CEO)</i>"]
  end
  RAW --> PIPE
  VEDA <-->|reads rules / writes learnings| PIPE
  PIPE --> O
  ENG -.documents.-> IDEA
  OUT -.numbers.-> IDEA
  classDef inp fill:#e3f2fd,stroke:#1565c0;
  classDef eng fill:#ede7f6,stroke:#5e35b1;
  classDef brain fill:#e8f5e9,stroke:#2e7d32;
  classDef out fill:#fff3e0,stroke:#ef6c00;
  classDef idea fill:#fce4ec,stroke:#c2185b;
  class RAW inp;
  class PIPE eng;
  class K brain;
  class O out;
  class ID idea;
```

---

## 3. The pipeline — 8 stages


```mermaid
flowchart LR
  A["1 · EXTRACT<br/>3 platforms → clean list<br/>(name, brand, price, size, image)"]
  B["2 · NORMALIZE<br/>standardize brand / size /<br/>variant / flavour"]
  C["3 · BLOCK<br/>bucket by size + pack<br/>(makes it scale)"]
  D["4 · MATCH<br/>attribute gates +<br/>fuzzy name"]
  E["5 · CLUSTER<br/>union-find →<br/>one master product"]
  F["6 · GUARDS<br/>price-fence ·<br/>nothing lost/invented"]
  G["7 · AI-VERIFY<br/>certify or hold"]
  H["8 · GOLDEN TITLE<br/>+ 7 use-cases"]
  A --> B --> C --> D --> E --> F --> G --> H
  classDef rule fill:#ede7f6,stroke:#5e35b1,color:#311b92;
  classDef ai fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20;
  class A,B,C,D,E,F rule;
  class G,H ai;
```

---

## 4. The matching brain (how it decides "same product?")


```mermaid
flowchart TD
  S["Two products<br/>(different platforms, same bucket)"] --> Q1{same size?}
  Q1 -->|no| X["❌ NOT a match"]
  Q1 -->|yes| Q2{same pack count?}
  Q2 -->|no| X
  Q2 -->|yes| Q3{"same variant / flavour?"}
  Q3 -->|no| X
  Q3 -->|yes| Q4{same brand?}
  Q4 -->|no| X
  Q4 -->|yes| Q5{name similarity}
  Q5 -->|high| M1["✅ match · confidence 0.95"]
  Q5 -->|medium| M2["✅ match · confidence 0.85"]
  Q5 -->|weak| M3["✅ match · confidence 0.75"]
  classDef no fill:#ffebee,stroke:#c62828,color:#b71c1c;
  classDef yes fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20;
  class X no;
  class M1,M2,M3 yes;
```

---

## 5. The trust gate (why we're never wrong on what we show)


```mermaid
flowchart TD
  M["Cross-platform match"] --> P{"prices disagree ≥ 35%?"}
  P -->|yes| H["🔒 needs_review.csv<br/>(held — not shown)"]
  P -->|no| AI{"AI: truly the same product?<br/>(flavour vs noise, brand vs line)"}
  AI -->|certain| V["✅ verified.csv<br/>(SHOWN — 100% precision)"]
  AI -->|unsure| H
  classDef shown fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20,font-weight:bold;
  classDef held fill:#fff3e0,stroke:#ef6c00,color:#e65100;
  class V shown;
  class H held;
```

---

## 6. The self-learning loop (the moat)


```mermaid
flowchart LR
  D["🐛 mistake / new case<br/>(e.g. 7UP labelled 'Pepsi Imported')"] --> R["📝 encode as a rule in veda"]
  R --> T["🧪 add a regression test"]
  T --> RUN["♻️ next run auto-applies it"]
  RUN --> S["🤖 machine catches it itself"]
  S -.->|knowledge compounds| D
  classDef loop fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20;
  class D,R,T,RUN,S loop;
```

---

## 7. The accuracy loop (the steering wheel)


```mermaid
flowchart LR
  G["📋 gold set<br/>(human-verified truth)"] --> SC["📊 score:<br/>precision + recall"]
  SC --> BAR{"meets bar?<br/>P ≥ 99% · R ≥ 70%"}
  BAR -->|yes| SHIP["🚀 ship"]
  BAR -->|recall low| REC["🎯 recover matches<br/>(vision-AI on held pairs)"]
  BAR -->|precision low| TIGHT["🔒 hold more"]
  REC --> G
  TIGHT --> G
  classDef ok fill:#e8f5e9,stroke:#2e7d32;
  classDef fix fill:#fff3e0,stroke:#ef6c00;
  class SHIP ok;
  class REC,TIGHT fix;
```

---

## 8. What comes out (the product)


```mermaid
flowchart LR
  V["✅ verified golden products<br/>(574 matches)"] --> U1["💰 price comparison<br/>+ positioning"]
  V --> U2["🏷️ discount depth"]
  V --> U3["📦 out-of-stock rate"]
  V --> U4["🔍 assortment gaps<br/>(white-space)"]
  V --> U5["📊 share of shelf"]
  classDef v fill:#fff8e1,stroke:#f9a825,font-weight:bold;
  classDef u fill:#e1f5fe,stroke:#0277bd;
  class V v;
  class U1,U2,U3,U4,U5 u;
```

---

## Scorecard (today)

| Metric | Result |
|---|---|
| Category coverage | **5 categories complete — cold-drinks, biscuits, chips-namkeen, chocolates, tea-coffee (45 subcategories)** |
| Certified matches shown | **574** |
| Precision (on shown) | **100%** ✅ (bar: ≥99%) |
| Recall | **92.8%** ✅ (bar: ≥70%) |
| Brands known (cumulative) | **215+** |
| Self-checks (regression) | **17 / 17 green** |

## The one-line story
> **Many messy listings in → one verified golden product out. Rules for scale, AI for accuracy, and we never show a match we're not sure of — measured at 100% precision.**

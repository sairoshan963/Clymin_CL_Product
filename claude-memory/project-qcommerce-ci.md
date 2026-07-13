---
name: project-qcommerce-ci
description: The Q-Commerce Competitive Intelligence product Roshan is building/learning
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan is learning about + planning to build a **Q-Commerce Competitive Intelligence product** — a tool that tracks competitors for FMCG brands across India's quick-commerce platforms: **Blinkit, Instamart, Zepto**.

**How the product works (layers):**
1. **Scraper** runs daily in background → collects: brand, SKU, price, MRP, rating, stock, shelf position.
2. **Use cases** = business questions the data answers (12 core + category-specific extras).
3. **Features** on dashboard = groups of use cases. Rough grouping: 💰 Pricing Intelligence (UC1-5), 📅 Promo Planner (UC6), 📊 Shelf & Visibility (UC7-8), 🚨 Smart Alerts (UC9-12).
4. **Dashboards per role** = ONE product, multiple views (like Swiggy: same app, different views for customer vs restaurant). Each target-buyer role sees their own relevant view.

**Key model:** Brand vs Brand, on 3 platforms, tracked by SKU, every day. No retailer in the picture.

**SCOPE (important):** Data scraping/collection is handled by a **separate team** — NOT Roshan's responsibility. Roshan's team **builds the product ON TOP of that data**: the use cases, features, dashboards, insights, alerts. So treat scraped data as a given input (assume a data source/feed exists) and focus all product-engineering effort on turning that data into useful features for the target-buyer roles.

**Status as of 2026-07-07:** VERY EARLY — work started only ~2026-07-06 (1 day in). Roshan has only **partial clarity** right now; this is expected. Many **inputs are still pending from Yash** and will come to Roshan over time. So: DON'T assume full clarity or lock big plans prematurely. Work with what's known, keep decisions provisional, and treat incoming Yash inputs as the source of truth that updates our direction. Full clarity will come in future.

Learning done so far: covered the 12 core use cases in depth using Cold Drinks & Juices as the example category.

**BUSINESS MODEL:** We (Roshan's company) BUILD the Competitive Intelligence product and PITCH/SELL it to clients. The customers are the **FMCG brands themselves** — ~**5000+ brands** across the 29 categories in the sheet (that's the total addressable market / customer base). The product must be genuinely **helpful to those brands** so they buy and keep using it. So product value = does it help a brand make/save money (better pricing, catch OOS, spot rivals, etc.). The "Target buyer" and "Measurable impact" columns in the sheet are effectively the SALES PITCH to each brand role. B2B SaaS-style: sell insights to brands.

**NATURE OF THE PROJECT (important mindset):** This is NOT a normal fixed-spec project. It is a **learning, evolving product** — concepts and insights will keep changing over time. Direction comes from **clients (the FMCG brands)**: we learn from them and continuously **change/refine the insights** the product gives. So everything is provisional by design. As product engineer: embrace ambiguity, treat all current plans as drafts, build things flexible enough to change, and update the insight logic as client learning comes in. Don't over-engineer or hard-lock concepts early — expect re-work as understanding grows.

**Pending inputs:** Still evolving; don't over-push. Roshan relays Yash's inputs as they arrive.

**✅ YASH INPUT (2026-07-07):** *"Check with Akash — they've scraped some Bangalore location data across Blinkit, Zepto and Instamart. For now, use that data to build the mapping engine and apply the use-cases."*
- **Confirmed task:** BUILD THE MAPPING ENGINE + APPLY THE USE-CASES on the Bangalore data. This is our first real deliverable.
- **Data owner = Akash** (data team). Get data from Akash. The `Blinkit_/Instamart_/zepto_ 560001` folders already in the repo are (likely) that scraped data — confirm with Akash it's the right/complete set.
- Resolves prior open questions: mapping IS ours to build; data is raw scraped (we extract+map); first deliverable is clear.

**People:** **Yash** = who Roshan reports to (gives inputs, verifies outputs). **Akash** = data team; scraped the Bangalore data across Blinkit/Zepto/Instamart; source for the raw data.

**Reporting / workflow:** Roshan reports to **Yash**. Yash provides inputs to the work and **verifies the outputs**. So work should be produced in a form that's easy to report to Yash and easy for Yash to review/sign off. Frame deliverables, decisions, and progress with that review loop in mind (clear, presentable, verifiable).

Source files: see [[reference-qcommerce-files]]. Learner context: [[user-roshan]]. Explain style: [[feedback-explain-style]].

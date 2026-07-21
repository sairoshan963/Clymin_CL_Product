# Clymin Competitive Intelligence

# POC Architecture Blueprint (v1.0)

## Purpose

This document defines the **Proof of Concept (POC)** architecture for
Clymin Competitive Intelligence.

The goal is **not** to build a production-scale platform yet.

The goal is to prove one hypothesis:

> Can we accurately determine whether two products from different
> quick-commerce platforms represent the same product using text and
> images?

If this POC succeeds, the architecture can later evolve into a
production system.

------------------------------------------------------------------------

# POC Principles

-   Keep the architecture simple.
-   Validate the core matching logic first.
-   Use AI only where it adds value.
-   Avoid premature optimization.
-   Build something easy to test and iterate.

------------------------------------------------------------------------

# POC Architecture

``` text
Scraper
    │
    ▼
Normalization
    │
    ▼
Candidate Pair Generation
    │
    ▼
SigLIP Image Similarity
    │
    ▼
AI Judge
(Text + Image + Price)
    │
 ┌──┴──────────────┐
 │                 │
Confident      Uncertain
 │                 │
 ▼                 ▼
Matched      Qwen2.5-VL-7B
                  │
                  ▼
            Final Decision
```

------------------------------------------------------------------------

# Component Details

## 1. Scraper

Responsibilities: - Scrape product data - Download product images -
Store raw product information

Output: - Product name - Brand - Price - MRP - Image URL - Platform -
Category

------------------------------------------------------------------------

## 2. Normalization

Normalize important attributes:

-   Brand
-   Category
-   Product Type
-   Variant
-   Pack Count
-   Size
-   Flavour

Purpose: Different retailers often describe the same product
differently. Normalization makes them comparable.

------------------------------------------------------------------------

## 3. Candidate Pair Generation

Instead of comparing every product with every other product:

-   Compare within the same category
-   Compare similar brands
-   Compare similar sizes

This greatly reduces unnecessary comparisons.

------------------------------------------------------------------------

## 4. SigLIP Image Similarity

Purpose:

Compare product images.

Example:

Image A ↓

SigLIP

↑

Image B

Output:

-   Embedding
-   Similarity Score

Example:

Similarity = 0.94

This score becomes an input to the AI Judge.

------------------------------------------------------------------------

## 5. AI Judge

Inputs:

-   Normalized attributes
-   Product name
-   Price
-   MRP
-   SigLIP similarity

Responsibilities:

-   Decide if products match
-   Explain the decision
-   Return confidence

Example Output

``` json
{
  "decision":"Matched",
  "confidence":96,
  "reason":"Brand, size and image match."
}
```

------------------------------------------------------------------------

## 6. Qwen2.5-VL-7B

Only used when the AI Judge is uncertain.

Responsibilities:

-   Compare packaging
-   Read labels (OCR)
-   Detect pack count
-   Identify variant differences
-   Make the final decision

This keeps inference costs low while handling difficult cases.

------------------------------------------------------------------------

# Why SigLIP?

-   Strong image embeddings
-   Excellent for similarity search
-   Lightweight enough for a POC
-   Easy to replace later if needed

------------------------------------------------------------------------

# Why Qwen2.5-VL?

-   Understands both text and images
-   Reads packaging
-   Performs OCR
-   Reasons about visual differences

Ideal for ambiguous product pairs.

------------------------------------------------------------------------

# What We Are NOT Building Yet

To keep the POC focused, we intentionally skip:

-   Microservices
-   Kafka / Redis queues
-   Kubernetes
-   Distributed workers
-   FAISS optimization
-   Feedback learning loop
-   Human review queue
-   Complex confidence engine
-   Model versioning
-   Advanced monitoring

These belong to the production phase.

------------------------------------------------------------------------

# Success Criteria

The POC is successful if it can:

-   Normalize retailer data correctly
-   Generate meaningful candidate pairs
-   Use SigLIP to compare product images
-   Use AI Judge to classify products accurately
-   Use Qwen2.5-VL only for uncertain cases
-   Produce high matching accuracy on real quick-commerce data

------------------------------------------------------------------------

# Future Production Roadmap

Once the POC is validated, future improvements may include:

-   Distributed processing
-   FAISS vector search
-   Feedback learning
-   Human review
-   Monitoring dashboards
-   Model versioning
-   Cost optimization
-   Large-scale deployment

These enhancements should be added only after the core matching approach
is proven.

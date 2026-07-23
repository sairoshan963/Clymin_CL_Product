# DEPRECATED — old monolithic rival pipeline (retired 2026-07-23)

`rival_map.py` · `rival_gate.py` · `make_rival_review.py` were the FIRST-cut rival pipeline.
They are SUPERSEDED by the staged pipeline (`stage4_map.py` · `stage5_gate.py` · `stage5_review.py`)
and wrote the SAME output paths (rivals.json / RIVAL_REVIEW.html), causing a schema schism and
"which gate ran?" confusion. Kept for reference only — DO NOT RUN. Nothing live imports them.

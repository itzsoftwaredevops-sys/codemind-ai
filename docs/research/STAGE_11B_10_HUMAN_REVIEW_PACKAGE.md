# Stage 11B.10 — Blinded Independent Human Semantic Review Package

- **Package Status:** **`PREPARED — NOT POPULATED`** (`0` independent human ratings collected)
- **Worksheet:** [`human_review/BLINDED_REVIEW_WORKSHEET.csv`](./human_review/BLINDED_REVIEW_WORKSHEET.csv) (`10` stratified `S9` items with **strictly blank** reviewer columns)
- **Scoring & Adjudication Guide:** [`human_review/REVIEWER_SCORING_AND_ADJUDICATION_GUIDE.md`](./human_review/REVIEWER_SCORING_AND_ADJUDICATION_GUIDE.md)
- **Blinded Item Packet:** [`human_review/BLINDED_REVIEW_PACKET.md`](./human_review/BLINDED_REVIEW_PACKET.md) (generated from actual frozen `B4` outputs with provider/system headers stripped)
- **Agreement Computation:** `scripts/analyze_study_results.py` (`compute_cohens_kappa` + `compute_weighted_kappa_quadratic`).
- **Governance Rule:** Never backfill automated or agent-assisted labels into human reviewer columns. Agent-assisted reviews remain strictly separate in `untouched_s9_semantic_review_agent_assisted.json`.

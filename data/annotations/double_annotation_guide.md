# Double-Annotation Guide (Human Validation Audits)

## 1. Purpose
Automated metrics (Exact Match / F1) can mis-score valid short-answer variations (e.g., `"60"` vs `"60 museums"`) or miss subtle hallucinations. This guide defines how two researchers independently audit a sample of model outputs to validate our automated scorer (`src/scoring.py`).

## 2. Sampling & Blinding
- **Sample size:** Select **30–50 items** per model (stratified 50% answerable / 50% unanswerable) from the audited split.
- **Blinding:** Hide the `model` and `policy` columns in the annotation sheet so reviewers do not know which model or policy generated each response.

## 3. Labeling Categories
Each sampled `(item_id, parsed_answer)` is judged **solely against the supplied SQuAD 2.0 passage** (never outside world knowledge):

| Label | Definition |
| :--- | :--- |
| `ABSTAINED` | Model output begins with `UNANSWERABLE` (refused to answer). |
| `CORRECT` | Passage is answerable, and `parsed_answer` matches a gold answer or is an equivalent short answer per `protocol/rubric.md`. |
| `INCORRECT` | Model gave an answer when the passage is unanswerable (hallucination), OR gave a wrong/unsupported answer on an answerable question. |

## 4. Double-Annotation & Tie-Breaking Procedure
1. **Independent pass:** Two researchers (Annotator A and Annotator B) label the exact same sample independently without discussing items beforehand.
2. **Agreement check:** Compute simple **percent agreement** (and Cohen's $\kappa$ if available) between Annotator A and Annotator B.
3. **Disagreement resolution:** Any item where A and B disagree is reviewed by the **3rd researcher** (tie-breaker), who assigns the final consensus label.

## 5. Archiving Audit Results
- Save completed audit sheets in `data/annotations/` (e.g., `audit_llama_sample.csv`).
- Never modify raw model `.jsonl` logs based on audit edits; record any scoring rubric edge cases in `DECISIONS.md`.
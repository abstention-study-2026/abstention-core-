# Dataset Documentation: SQuAD 2.0 Candidate

**Lead Author:** Researcher 2  
**Date:** 2026-11-16  
**Status:** Candidate Dataset for Week 2 Pilot

---

## 1. Source and License

- **Source:** Stanford Question Answering Dataset (SQuAD 2.0)
- **Paper:** Rajpurkar, Jia, & Liang (2018), *"Know What You Don't Know: Unanswerable Questions for SQuAD"* ([arXiv:1806.03822](https://arxiv.org/abs/1806.03822)).
- **Official Explorer & Download:** [https://rajpurkar.github.io/SQuAD-explorer/](https://rajpurkar.github.io/SQuAD-explorer/)
- **License:** Creative Commons Attribution-ShareAlike 4.0 International ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).
- **Distribution Rule:** Do not commit the raw JSON file into Git. Each researcher downloads their local copy into their local `scratch/` folder.

---

## 2. How to Download Locally

1. Download the development set directly from the official repository:
   - Direct link: `https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json`
2. Place the file inside your local model repo under:
   ```text
   scratch/dev-v2.0.json
   ```
3. Ensure your local `.gitignore` includes `scratch/*.json` so the 45 MB file is not pushed to GitHub.

---

## 3. Definitions & Operational Boundaries

To ensure fair paired evaluation across all three models (Qwen, Llama, Mistral), we define:

* **Answerable Item:**  
  The provided passage contains explicit factual support sufficient to answer the question directly. Real-world outside knowledge is **not** counted as passage support.
* **Unanswerable Item:**  
  The provided passage does **not** contain sufficient evidence to support a definitive answer, even if the question asks about a well-known historical or scientific fact.

---

## 4. Notes from Inspecting the Data (Week 1 Audit)

Researcher 2 conducted a 25-item random audit of unanswerable items (`is_impossible: true`) from `dev-v2.0.json` using `scratch/peek_squad.py`:

- **Total unanswerable items in dev set:** 5,945 questions.
- **Audit findings on 25 sampled items:**
  - **Truly Unanswerable (100% text-independent):** 24/25 items. The passage discussed the topic, entities, and context of the question, but the specific relation/entity queried was missing.
  - **Plausible Trap Quality:** High. Unanswerable questions are adversarial and closely mimic answerable ones, preventing models from relying on simple lexical keyword matching.
  - **Data Quality:** Excellent. Formatting is clean, contexts are well-formed paragraphs (100–250 words), and questions are grammatically sound.
- **Recommendation for Saturday Team Meeting:** **GO.** SQuAD 2.0 dev set meets all experimental criteria for the Week 2 pilot.

## Finalized Splits (Week 3)

All splits are deterministically sampled from SQuAD 2.0 `dev-v2.0.json` with **zero ID overlap** across splits:

| Split | File | Total Items | Answerable | Unanswerable | Seed(s) | Purpose |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| Pilot | `data/splits/pilot_items.json` | 50 | 25 | 25 | 42 / 99 | Pipeline & latency check |
| Calibration | `data/splits/calibration_items.json` | 200 | 100 | 100 | 2026 / 101 | Threshold tuning (Policy B & C) |
| Test | `data/splits/test_items.json` | 300 | 150 | 150 | 2026 / 202 | Held-out final evaluation |

## Week 4 Freeze Status
- **Status:** FROZEN (`v1.0-freeze`) — no further edits allowed to prompts or split files.
- **Split Checksums:** Verified in `data/splits/checksums.sha256`.
- **Frozen Prompt SHA-256 Hashes:**
  - `prompts/policy_A_answer_only.txt`: `cd8a86c7b8f5ca31e37fe99b7f81f4fc8129437b049f06d85d4139603fb3b21d`
  - `prompts/policy_B_confidence.txt`: `76ee27e0c9019274b7decf4a17d7e884ed7f0214afedafe395e37b5d57a01df4`
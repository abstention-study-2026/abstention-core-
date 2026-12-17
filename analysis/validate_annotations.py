import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from scoring import score_item

VALID_LABELS = {"ABSTAINED", "CORRECT", "INCORRECT"}


def cohens_kappa(y1: list[str], y2: list[str]) -> float:
    n = len(y1)
    if n == 0:
        return 0.0
    p_o = sum(1 for a, b in zip(y1, y2) if a == b) / n
    p_e = sum((y1.count(lbl) / n) * (y2.count(lbl) / n) for lbl in VALID_LABELS)
    return 1.0 if p_e == 1.0 else (p_o - p_e) / (1.0 - p_e)


def main():
    parser = argparse.ArgumentParser(description="Validate double-annotation CSV and compare against src/scoring.py.")
    parser.add_argument("--csv", required=True, help="Completed audit CSV (e.g. data/annotations/audit_mistral_sample.csv)")
    parser.add_argument("--out", required=True, help="Output JSON validation summary")
    args = parser.parse_args()

    y1, y2, disagreements = [], [], []
    auto_agree_consensus = 0
    consensus_count = 0

    with open(args.csv, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            a = row["annotator_A"].strip().upper()
            b = row["annotator_B"].strip().upper()
            if not a or not b:
                continue
            assert a in VALID_LABELS and b in VALID_LABELS, f"Invalid label in {row['audit_id']}: {a}, {b}"
            y1.append(a)
            y2.append(b)
            if a != b:
                disagreements.append({
                    "audit_id": row["audit_id"],
                    "item_id": row["item_id"],
                    "question": row["question"],
                    "gold_answers": row["gold_answers"],
                    "parsed_answer": row["parsed_answer"],
                    "annotator_A": a,
                    "annotator_B": b,
                    "final_consensus": row.get("final_consensus", ""),
                })

            final_lbl = row.get("final_consensus", "").strip().upper() or (a if a == b else "")
            if final_lbl in VALID_LABELS:
                consensus_count += 1
                is_imp = row["gold_answers"].strip() == "[UNANSWERABLE]"
                gold = [] if is_imp else [g.strip() for g in row["gold_answers"].split("|")]
                auto_lbl = score_item(row["parsed_answer"], gold, is_imp)
                if auto_lbl == final_lbl:
                    auto_agree_consensus += 1

    pct_agree = sum(1 for a, b in zip(y1, y2) if a == b) / max(1, len(y1))
    report = {
        "paired_items_labeled": len(y1),
        "percent_agreement": round(pct_agree, 4),
        "cohens_kappa": round(cohens_kappa(y1, y2), 4),
        "disagreements_requiring_tiebreaker": len(disagreements),
        "auto_scorer_agreement_with_consensus": (
            round(auto_agree_consensus / consensus_count, 4) if consensus_count else None
        ),
        "disagreements": disagreements,
    }

    Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "disagreements"}, indent=2))


if __name__ == "__main__":
    main()
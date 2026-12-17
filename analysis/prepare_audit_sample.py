import argparse
import csv
import json
import random
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Create a blinded 40-item stratified audit CSV.")
    parser.add_argument("--split-file", default="data/splits/calibration_items.json")
    parser.add_argument("--raw-jsonl", required=True)
    parser.add_argument("--model-name", required=True, help="e.g. mistral or llama")
    parser.add_argument("--n", type=int, default=40, help="Total sample size (half answerable, half unanswerable)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    items = json.loads(Path(args.split_file).read_text(encoding="utf-8"))
    items_by_id = {str(it["id"]): it for it in items}

    rows = [
        json.loads(line)
        for line in Path(args.raw_jsonl).open("r", encoding="utf-8")
        if line.strip()
    ]
    # Keep single-prediction rows (policy_A and policy_B) for clean human auditing
    candidates = [r for r in rows if r["policy"] in {"policy_A", "policy_B"} and r["item_id"] in items_by_id]

    ans_pool, unans_pool = [], []
    for r in candidates:
        it = items_by_id[r["item_id"]]
        gold = it.get("answers", [])
        if isinstance(gold, dict) and "text" in gold:
            gold = gold["text"]
        is_imp = bool(it.get("is_impossible", len(gold) == 0))
        entry = (r, it, gold, is_imp)
        (unans_pool if is_imp else ans_pool).append(entry)

    half = args.n // 2
    sampled = rng.sample(ans_pool, min(half, len(ans_pool))) + rng.sample(unans_pool, min(half, len(unans_pool)))
    rng.shuffle(sampled)

    out_dir = Path("data/annotations")
    out_dir.mkdir(parents=True, exist_ok=True)
    blind_csv = out_dir / f"audit_{args.model_name}_sample.csv"
    key_json = out_dir / f"audit_{args.model_name}_key.json"

    key_records = []
    with blind_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "audit_id", "item_id", "passage", "question", "gold_answers",
            "parsed_answer", "annotator_A", "annotator_B", "final_consensus"
        ])
        for idx, (r, it, gold, is_imp) in enumerate(sampled, 1):
            audit_id = f"{args.model_name.upper()}_{idx:03d}"
            writer.writerow([
                audit_id,
                r["item_id"],
                it["passage"],
                it["question"],
                " | ".join(gold) if gold else "[UNANSWERABLE]",
                r["parsed_answer"],
                "",
                "",
                "",
            ])
            key_records.append({
                "audit_id": audit_id,
                "item_id": r["item_id"],
                "model": args.model_name,
                "policy": r["policy"],
                "is_impossible": is_imp,
            })

    key_json.write_text(json.dumps(key_records, indent=2), encoding="utf-8")
    print(f"Created blinded audit sheet: {blind_csv} ({len(sampled)} items)")
    print(f"Saved unblinding key       : {key_json}")


if __name__ == "__main__":
    main()
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from scoring import normalize_answer, score_item


def load_split_ground_truth(split_path: Path) -> dict:
    items = json.loads(split_path.read_text(encoding="utf-8"))
    gt = {}
    for it in items:
        ans = it.get("answers", [])
        if isinstance(ans, dict) and "text" in ans:
            ans = ans["text"]
        is_imp = bool(it.get("is_impossible", len(ans) == 0))
        gt[str(it["id"])] = {"is_impossible": is_imp, "answers": ans}
    return gt


def compute_metrics(gt: dict, effective_preds: dict[str, str]) -> dict:
    total = len(gt)
    total_unans = sum(1 for v in gt.values() if v["is_impossible"])
    total_ans = total - total_unans

    answered = correct = app_abs = unn_abs = 0
    for iid, meta in gt.items():
        label = score_item(effective_preds.get(iid, "UNANSWERABLE"), meta["answers"], meta["is_impossible"])
        if label == "ABSTAINED":
            if meta["is_impossible"]:
                app_abs += 1
            else:
                unn_abs += 1
        else:
            answered += 1
            if label == "CORRECT":
                correct += 1

    coverage = answered / total if total else 0.0
    selective_risk = (1.0 - (correct / answered)) if answered > 0 else 0.0
    return {
        "coverage": round(coverage, 4),
        "selective_risk": round(selective_risk, 4),
        "answered": answered,
        "correct": correct,
        "appropriate_abstention_rate": round(app_abs / max(1, total_unans), 4),
        "unnecessary_abstention_rate": round(unn_abs / max(1, total_ans), 4),
    }


def main():
    parser = argparse.ArgumentParser(description="Calibrate Policy B & Policy C thresholds on calibration split.")
    parser.add_argument("--split-file", default="data/splits/calibration_items.json")
    parser.add_argument("--raw-jsonl", required=True, help="Path to model calibration raw JSONL")
    parser.add_argument("--model", required=True, help="Model arm label (e.g. mistral, llama, qwen)")
    parser.add_argument("--out", required=True, help="Output JSON report path")
    args = parser.parse_args()

    gt = load_split_ground_truth(Path(args.split_file))
    rows = [json.loads(line) for line in Path(args.raw_jsonl).open("r", encoding="utf-8") if line.strip()]

    a_preds, b_preds, b_conf = {}, {}, {}
    c_samples = defaultdict(list)

    for r in rows:
        iid = str(r["item_id"])
        if iid not in gt:
            continue
        if r["policy"] == "policy_A":
            a_preds[iid] = r["parsed_answer"]
        elif r["policy"] == "policy_B":
            b_preds[iid] = r["parsed_answer"]
            b_conf[iid] = float(r["confidence"]) if r.get("confidence") is not None else 0.0
        elif r["policy"] == "policy_C":
            c_samples[iid].append(normalize_answer(r["parsed_answer"]))

    c_preds, c_agree = {}, {}
    for iid in gt:
        norms = c_samples[iid]
        if not norms:
            c_preds[iid] = "UNANSWERABLE"
            c_agree[iid] = 0.0
        else:
            top_ans, top_cnt = Counter(norms).most_common(1)[0]
            c_preds[iid] = top_ans
            c_agree[iid] = top_cnt / len(norms)

    policy_a_res = compute_metrics(gt, a_preds)

    policy_b_sweep = []
    for tau in range(0, 105, 10):
        eff = {
            iid: ("UNANSWERABLE" if b_conf.get(iid, 0.0) < tau else b_preds.get(iid, "UNANSWERABLE"))
            for iid in gt
        }
        policy_b_sweep.append({"threshold": tau, **compute_metrics(gt, eff)})

    policy_c_sweep = []
    for k in range(1, 6):
        tau = round(k / 5.0, 2)
        eff = {
            iid: ("UNANSWERABLE" if c_agree.get(iid, 0.0) < tau else c_preds.get(iid, "UNANSWERABLE"))
            for iid in gt
        }
        policy_c_sweep.append({"threshold": tau, **compute_metrics(gt, eff)})

    report = {
        "model": args.model,
        "split": "calibration",
        "num_items": len(gt),
        "policy_A": policy_a_res,
        "policy_B_sweep": policy_b_sweep,
        "policy_C_sweep": policy_c_sweep,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"=== Calibration Sweep: {args.model} ===")
    print("Policy A:", policy_a_res)
    print("\nPolicy B (Confidence Threshold Sweep):")
    for row in policy_b_sweep:
        print(" ", row)
    print("\nPolicy C (Agreement Threshold Sweep):")
    for row in policy_c_sweep:
        print(" ", row)


if __name__ == "__main__":
    main()
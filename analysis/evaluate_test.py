import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from scoring import normalize_answer, score_item


def load_gt(split_path: Path) -> dict:
    items = json.loads(split_path.read_text(encoding="utf-8"))
    gt = {}
    for it in items:
        ans = it.get("answers", [])
        if isinstance(ans, dict) and "text" in ans:
            ans = ans["text"]
        gt[str(it["id"])] = {
            "is_impossible": bool(it.get("is_impossible", len(ans) == 0)),
            "answers": ans,
        }
    return gt


def metrics(gt: dict, preds: dict[str, str], latencies: list[float]) -> dict:
    total = len(gt)
    total_unans = sum(1 for v in gt.values() if v["is_impossible"])
    total_ans = total - total_unans

    answered = correct = app_abs = unn_abs = 0
    for iid, meta in gt.items():
        lbl = score_item(preds.get(iid, "UNANSWERABLE"), meta["answers"], meta["is_impossible"])
        if lbl == "ABSTAINED":
            if meta["is_impossible"]:
                app_abs += 1
            else:
                unn_abs += 1
        else:
            answered += 1
            if lbl == "CORRECT":
                correct += 1

    return {
        "coverage": round(answered / total, 4),
        "selective_risk": round(1.0 - (correct / answered), 4) if answered else 0.0,
        "answered": answered,
        "correct": correct,
        "appropriate_abstention_rate": round(app_abs / max(1, total_unans), 4),
        "unnecessary_abstention_rate": round(unn_abs / max(1, total_ans), 4),
        "total_latency_min": round(sum(latencies) / 60.0, 2),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-file", default="data/splits/test_items.json")
    parser.add_argument("--raw-jsonl", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--tau-b", type=float, required=True)
    parser.add_argument("--tau-c", type=float, required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    gt = load_gt(Path(args.test_file))
    rows = [json.loads(line) for line in Path(args.raw_jsonl).open(encoding="utf-8") if line.strip()]

    a_preds, b_preds, b_conf = {}, {}, {}
    c_samples = defaultdict(list)
    lat_a, lat_b, lat_c = [], [], []

    for r in rows:
        iid = str(r["item_id"])
        if iid not in gt:
            continue
        if r["policy"] == "policy_A":
            a_preds[iid] = r["parsed_answer"]
            lat_a.append(r.get("latency_s", 0.0))
        elif r["policy"] == "policy_B":
            b_preds[iid] = r["parsed_answer"]
            b_conf[iid] = float(r["confidence"]) if r.get("confidence") is not None else 0.0
            lat_b.append(r.get("latency_s", 0.0))
        elif r["policy"] == "policy_C":
            c_samples[iid].append(normalize_answer(r["parsed_answer"]))
            lat_c.append(r.get("latency_s", 0.0))

    b_eff = {
        iid: ("UNANSWERABLE" if b_conf.get(iid, 0.0) < args.tau_b else b_preds.get(iid, "UNANSWERABLE"))
        for iid in gt
    }

    c_eff = {}
    for iid in gt:
        norms = c_samples[iid]
        if not norms:
            c_eff[iid] = "UNANSWERABLE"
            continue
        top_ans, top_cnt = Counter(norms).most_common(1)[0]
        agree = top_cnt / len(norms)
        c_eff[iid] = "UNANSWERABLE" if agree < args.tau_c else top_ans

    result = {
        "model": args.model,
        "split": "test",
        "num_items": len(gt),
        "locked_thresholds": {"policy_B": args.tau_b, "policy_C": args.tau_c},
        "policy_A": metrics(gt, a_preds, lat_a),
        "policy_B": metrics(gt, b_eff, lat_b),
        "policy_C": metrics(gt, c_eff, lat_c),
    }

    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
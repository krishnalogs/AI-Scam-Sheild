import json
from pathlib import Path

from backend.engine import analyze

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD = 42


def main() -> None:
    examples = json.loads((ROOT / "tests" / "test_samples" / "examples.json").read_text(encoding="utf-8"))
    true_positive = false_positive = true_negative = false_negative = 0
    failures = []

    for example in examples:
        predicted_scam = analyze(example["text"])["score"] >= THRESHOLD
        actual_scam = example["label"] == "scam"
        if actual_scam and predicted_scam:
            true_positive += 1
        elif actual_scam:
            false_negative += 1
        elif predicted_scam:
            false_positive += 1
            failures.append(example)
        else:
            true_negative += 1

    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
    print(f"Threshold: score >= {THRESHOLD} is a likely scam")
    print("Confusion matrix (actual rows: scam, legitimate; predicted columns: scam, legitimate)")
    print(f"scam       {true_positive:3} {false_negative:3}")
    print(f"legitimate {false_positive:3} {true_negative:3}")
    print(f"Precision: {precision:.2%}")
    print(f"Recall:    {recall:.2%}")
    if failures:
        print("False positives:")
        for item in failures:
            print(f"- {item['id']}: {item['text']}")


if __name__ == "__main__":
    main()

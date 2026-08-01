import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


RECOMMENDED_MODELS = {
    "distilbert": "distilbert-base-uncased",
    "contracts_bert": "nlpaueb/bert-base-uncased-contracts",
    "legal_bert": "nlpaueb/legal-bert-base-uncased",
    "deberta_v3": "microsoft/deberta-v3-base",
}


def run_training(
    python_executable: str,
    trainer_script: Path,
    model_name: str,
    output_dir: Path,
    train_file: Path,
    valid_file: Path,
    test_file: Path,
    epochs: int,
    batch_size: int,
    max_length: int,
    learning_rate: float,
):
    cmd = [
        python_executable,
        str(trainer_script),
        "--train-file",
        str(train_file),
        "--valid-file",
        str(valid_file),
        "--test-file",
        str(test_file),
        "--model-name",
        model_name,
        "--output-dir",
        str(output_dir),
        "--epochs",
        str(epochs),
        "--batch-size",
        str(batch_size),
        "--max-length",
        str(max_length),
        "--learning-rate",
        str(learning_rate),
    ]
    subprocess.run(cmd, check=True)


def load_metrics(output_dir: Path) -> tuple[dict, dict]:
    valid_metrics = json.loads((output_dir / "validation_metrics.json").read_text(encoding="utf-8"))
    test_metrics_path = output_dir / "test_metrics.json"
    test_metrics = json.loads(test_metrics_path.read_text(encoding="utf-8")) if test_metrics_path.exists() else {}
    return valid_metrics, test_metrics


def main():
    parser = argparse.ArgumentParser(description="Benchmark multiple encoder backbones on the founder v2 clause dataset")
    parser.add_argument("--train-file", required=True)
    parser.add_argument("--valid-file", required=True)
    parser.add_argument("--test-file", required=True)
    parser.add_argument("--output-root", default="artifacts/backbone_benchmark")
    parser.add_argument("--models", nargs="*", default=list(RECOMMENDED_MODELS.values()))
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--python-executable", default=sys.executable)
    args = parser.parse_args()

    trainer_script = Path(__file__).resolve().parent / "train_clause_classifier_v2.py"
    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    rows = []
    for model_name in args.models:
        safe_name = model_name.replace("/", "__").replace("-", "_")
        model_output_dir = output_root / safe_name
        print(f"Benchmarking {model_name} -> {model_output_dir}")
        run_training(
            python_executable=args.python_executable,
            trainer_script=trainer_script,
            model_name=model_name,
            output_dir=model_output_dir,
            train_file=Path(args.train_file),
            valid_file=Path(args.valid_file),
            test_file=Path(args.test_file),
            epochs=args.epochs,
            batch_size=args.batch_size,
            max_length=args.max_length,
            learning_rate=args.learning_rate,
        )
        valid_metrics, test_metrics = load_metrics(model_output_dir)
        rows.append(
            {
                "model_name": model_name,
                "valid_accuracy": valid_metrics.get("eval_accuracy"),
                "valid_macro_f1": valid_metrics.get("eval_macro_f1"),
                "valid_weighted_f1": valid_metrics.get("eval_weighted_f1"),
                "test_accuracy": test_metrics.get("test_accuracy"),
                "test_macro_f1": test_metrics.get("test_macro_f1"),
                "test_weighted_f1": test_metrics.get("test_weighted_f1"),
                "artifact_dir": str(model_output_dir),
            }
        )

    leaderboard_path = output_root / "benchmark_leaderboard.csv"
    with leaderboard_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved benchmark leaderboard to {leaderboard_path}")


if __name__ == "__main__":
    main()

import argparse
import json
from pathlib import Path

from app.config import settings
from app.ml.embedder import vector_embedder


REQUIRED_FIELDS = {"clause_type", "text"}


def load_records(path: Path) -> list[dict]:
    suffix = path.suffix.lower()

    if suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("JSON benchmark file must contain a list of records")
        return payload

    if suffix == ".jsonl":
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    raise ValueError("Supported formats are .json and .jsonl")


def validate_records(records: list[dict]) -> list[dict]:
    validated = []
    for idx, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"Record at index {idx} is not an object")

        missing_fields = sorted(REQUIRED_FIELDS - set(record.keys()))
        if missing_fields:
            raise ValueError(
                f"Record at index {idx} is missing required fields: {', '.join(missing_fields)}"
            )

        text = str(record["text"]).strip()
        clause_type = str(record["clause_type"]).strip()
        if not text or not clause_type:
            raise ValueError(f"Record at index {idx} has empty text or clause_type")

        normalized = {
            **record,
            "text": text,
            "clause_type": clause_type,
            "benchmark_text": str(record.get("benchmark_text", text)).strip() or text,
            "tags": list(record.get("tags", [])),
        }
        validated.append(normalized)

    return validated


def main():
    parser = argparse.ArgumentParser(description="Seed Qdrant market clause benchmarks")
    parser.add_argument("input_file", help="Path to benchmark seed file (.json or .jsonl)")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=128,
        help="Number of records to upsert per batch",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional max number of records to load from the input file",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Drop and recreate the target collection before seeding",
    )
    args = parser.parse_args()

    input_path = Path(args.input_file)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if not vector_embedder.health_check():
        raise RuntimeError(
            f"Qdrant is not reachable at {settings.QDRANT_URL}"
        )

    records = validate_records(load_records(input_path))
    if args.limit is not None:
        records = records[: args.limit]

    inserted = vector_embedder.upsert_benchmarks(
        records,
        batch_size=max(1, args.batch_size),
        recreate=args.recreate,
    )
    info = vector_embedder.get_collection_info()
    points_count = vector_embedder.count_points()
    print(f"Inserted {inserted} benchmark records into {vector_embedder.collection_name}")
    print(
        json.dumps(
            {
                "collection_name": info["collection_name"],
                "status": str(info["status"]),
                "points_count": points_count,
                "vectors_count": info["vectors_count"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

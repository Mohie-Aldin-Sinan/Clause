import argparse
import json

from app.ml.embedder import vector_embedder


def main():
    parser = argparse.ArgumentParser(description="Inspect the configured Qdrant benchmark collection")
    parser.add_argument(
        "--sample-query",
        default=None,
        help="Optional text query to test vector retrieval",
    )
    parser.add_argument(
        "--clause-type",
        default=None,
        help="Clause type filter to use with --sample-query",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Maximum number of sample results to return",
    )
    args = parser.parse_args()

    if not vector_embedder.health_check():
        raise RuntimeError("Qdrant is not reachable")

    if not vector_embedder.collection_exists():
        raise RuntimeError(
            f"Collection {vector_embedder.collection_name} does not exist yet"
        )

    info = vector_embedder.get_collection_info()
    info["points_count"] = vector_embedder.count_points()
    print(json.dumps(info, indent=2, default=str))

    if args.sample_query and args.clause_type:
        results = vector_embedder.search_similar(
            args.sample_query,
            args.clause_type,
            limit=max(1, args.limit),
        )
        print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()

import argparse
from pathlib import Path

from benji_os import import_metrics, load_context


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Instagram export metrics into the canonical schema.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    ctx = load_context()
    output = Path(args.output) if args.output else ctx.repo_root / "exports" / "notion" / "performance_insights.csv"
    count = import_metrics(Path(args.input), output)
    print(f"Imported {count} rows into {output}")


if __name__ == "__main__":
    main()

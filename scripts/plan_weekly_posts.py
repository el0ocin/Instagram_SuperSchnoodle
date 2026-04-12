import json

from weekly_planner import scaffold_weekly_posts


def main() -> None:
    summary = scaffold_weekly_posts()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

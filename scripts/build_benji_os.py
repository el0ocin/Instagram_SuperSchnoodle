import json

from benji_os import run_build


def main() -> None:
    state = run_build()
    print(json.dumps(state["summary"], indent=2))


if __name__ == "__main__":
    main()

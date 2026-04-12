import argparse

from benji_os import generate_packet_for_assets, generate_packet_for_week


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a Benji content packet.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--week-folder")
    group.add_argument("--asset-id", action="append", dest="asset_ids")
    parser.add_argument("--label", help="Optional label for an on-demand asset packet.")
    args = parser.parse_args()
    if args.week_folder:
        _, relative_path = generate_packet_for_week(args.week_folder)
    else:
        _, relative_path = generate_packet_for_assets(args.asset_ids, args.label)
    print(relative_path)


if __name__ == "__main__":
    main()

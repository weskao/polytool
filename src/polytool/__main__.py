"""Package-wide commands for polytool."""

import argparse

from ._utils import DIST, run_update


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=DIST, description="Manage your polytool installation.")
    parser.add_argument("command", choices=["update"], help="Install the latest tagged release")
    parser.parse_args(argv)
    return run_update()


if __name__ == "__main__":
    raise SystemExit(main())

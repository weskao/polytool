"""Package-wide commands for polytool."""

import argparse
import sys

import update_kit

from ._utils import DIST, REPO


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog=DIST, description="Manage your polytool installation.")
    parser.add_argument("command", choices=["update"], help="Install the latest tagged release")
    parser.parse_args(argv)
    return update_kit.update(app=DIST, repo=REPO, dist=DIST, out=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())

"""vcadd — Append a Chinese word with Bopomofo reading to vChewing userdata-cht.txt."""

from __future__ import annotations

import sys
from os import getenv
from pathlib import Path
from stat import S_ISREG

from pypinyin import Style, lazy_pinyin

from polytool._utils import git_sync, is_git_repo, offer_update_after

FILE = (
    Path.home()
    / "Library/Containers/org.atelierInmu.inputmethod.vChewing"
    / "Data/Library/Application Support/vChewing/userdata-cht.txt"
)


def _to_bopomofo(word: str) -> str:
    return "-".join(lazy_pinyin(word, style=Style.BOPOMOFO))


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if args and args[0] in ("-h", "--help"):
        print("Usage: vcadd <Chinese word/phrase>")
        print("Set VCADD_DICTIONARY to the path of a custom userdata-cht.txt.")
        return 0
    return _main(args)


@offer_update_after
def _main(args: list[str]) -> int:
    if not args:
        print("Usage: vcadd <Chinese word/phrase>", file=sys.stderr)
        return 1
    if sys.platform != "darwin":
        print("vcadd requires macOS and the vChewing input method.", file=sys.stderr)
        return 1
    configured_path = getenv("VCADD_DICTIONARY")
    dictionary = Path(configured_path).absolute() if configured_path else FILE
    added: list[str] = []
    messages: list[str] = []
    try:
        if not S_ISREG(dictionary.stat().st_mode):
            raise FileNotFoundError(dictionary)
        content = dictionary.read_text(encoding="utf-8")
        existing = {
            line.split(maxsplit=1)[0]
            for line in content.splitlines()
            if line and not line.startswith("#") and not line.startswith(" ")
        }

        with dictionary.open("a", encoding="utf-8") as f:
            if content and not content.endswith("\n"):
                f.write("\n")
            for word in args:
                if word in existing:
                    messages.append(f"⏭️  Already exists: {word}")
                    continue
                entry = f"{word} {_to_bopomofo(word)}"
                f.write(entry + "\n")
                existing.add(word)
                added.append(entry)
                messages.append(f"✅ Added: {entry}")
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        print(f"vChewing user dictionary not found: {dictionary}", file=sys.stderr)
        print("Check VCADD_DICTIONARY or launch vChewing to create the default dictionary.", file=sys.stderr)
        return 1
    except PermissionError:
        print(f"vcadd: permission denied accessing {dictionary}", file=sys.stderr)
        print(
            "Choose an accessible user dictionary folder in vChewing settings and set "
            "VCADD_DICTIONARY to its userdata-cht.txt path.",
            file=sys.stderr,
        )
        return 1

    for message in messages:
        print(message)

    if added:
        repo_dir = dictionary.parent
        if is_git_repo(repo_dir):
            words = ", ".join(w.split()[0] for w in added)
            git_steps = git_sync(repo_dir, dictionary, f"feat(userdata-cht): add phrase {words}")
            if git_steps:
                print("📦 Git: " + " → ".join(git_steps))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

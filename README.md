# polytool

Personal text, image, conversion, and vChewing command-line utilities packaged
as one Python project.

## Requirements

- Python 3.10 or newer
- [`uv`](https://docs.astral.sh/uv/)
- Optional external binaries for image and document conversion

## Install

```sh
uv tool install --from git+https://github.com/weskao/polytool.git polytool
```

For an editable checkout:

```sh
git clone https://github.com/weskao/polytool.git
cd polytool
uv sync --locked
uv tool install --editable .
```

## Updates

The tools use `update-kit` to check GitHub release tags during interactive use.
The check caches its result for 10 minutes. After a successful command, a newer
release opens a terminal menu with the version and a link to its release notes.
Use ↑/↓ to choose **Update now**, **Skip**, or **Skip until next version** and
Enter to confirm. Press q, Esc, or Ctrl+C to skip for this run. The last option
remembers the skipped release across commands. A terminal without interactive
input or enough room shows a text reminder. Help and piped output skip the check.

```sh
polytool update
```

This command installs the latest tagged release of the whole package using
`uv tool` or `pipx`. Running it from an editable checkout switches the installed
commands to the tagged release and leaves the source files in the checkout intact.

## Commands

| Command | Purpose |
| --- | --- |
| `polytool update` | Install the latest tagged release of all polytool commands |
| `gtrans` | Translate text or files and copy the result to the clipboard |
| `charcount` | Count characters with an optional limit |
| `imgmin` | Compress images without modifying the originals |
| `resize-image` | Resize JPG, PNG, and WebP files with ImageMagick |
| `towebp` | Convert PNG/JPG/JPEG files to WebP |
| `html2md` | Convert HTML files to Markdown with pandoc |
| `vcadd` | Add Bopomofo entries to a vChewing user dictionary on macOS |

## Examples

### Translation

```sh
gtrans "Hello world"                  # English to Traditional Chinese
gtrans -s zh-TW -t en "你好"
gtrans -f notes.txt -t ja
gtrans -f notes.txt -w                # overwrite the source file
```

Text longer than 4,500 characters is split at line boundaries. Clipboard output
uses `pbcopy` on macOS, the Win32 clipboard on Windows, and `wl-copy`, `xclip`,
or `xsel` on Linux.

### Character counts

```sh
charcount "Hello world"
charcount -f notes.txt
charcount notes.txt        # a lone argument naming an existing file is read as a file;
                           # if it looks like a path but is missing, warns and counts the text
charcount -l 3000 "some text"
```

### Image compression

```sh
imgmin photo.jpg
imgmin logo.png --to-png
imgmin assets/ -r
imgmin assets/ 1                    # convert all supported files to JPEG
```

Outputs go to a sibling `imgmin-out/` directory. Originals are never modified.
The format-aware mode uses available tools such as `pngquant`, `oxipng`,
`jpegoptim`, `cwebp`, `svgo`, `gifsicle`, `sharp`, and macOS `sips`.

### Resize and convert

```sh
resize-image 100 100 avatar.png
resize-image -r 1280 720
resize-image -f 100 200 portrait.jpg

towebp
towebp -c -q 85

html2md "API Reference.html"
html2md
```

`resize-image` requires ImageMagick, `towebp` requires `cwebp`, and `html2md`
requires pandoc. On macOS the command offers to install a missing supported tool
with Homebrew; other platforms print the matching installation hint.

### vChewing

```sh
vcadd 蛋白質
vcadd 人工智慧 機器學習
```

`vcadd` is macOS-only. It appends Bopomofo readings to vChewing's
`userdata-cht.txt`. When that file belongs to a Git repository, `vcadd` commits
only the dictionary file, rebases, resolves append-only conflicts, and pushes
the update.

If macOS denies access to the default dictionary, choose a folder you can write
to in vChewing's dictionary settings. Copy any existing dictionary files into
that folder to keep your phrases. Use the input menu's **Open User Phrase
Dictionary Folder** action to check which folder vChewing is using, then point
`VCADD_DICTIONARY` at its existing `userdata-cht.txt` file.

```sh
export VCADD_DICTIONARY="$HOME/vChewing/userdata-cht.txt"
vcadd 人工智慧
```

See the [vChewing user phrase dictionary guide](https://vchewing.github.io/manual/userPhrases.html).

## Development

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv build
```

## License

[MIT](LICENSE)

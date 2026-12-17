"""Cross-platform tests for shared utility dispatch."""

from __future__ import annotations

import io
import os
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from os.path import relpath
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from polytool import _utils as u
from polytool import vcadd


class _PlatformMixin:
    def force_platform(self, *, macos=False, windows=False, linux=False):
        if not isinstance(self, unittest.TestCase):
            raise TypeError("platform mixin requires unittest.TestCase")
        for patcher in (
            mock.patch.object(u, "IS_MACOS", macos),
            mock.patch.object(u, "IS_WINDOWS", windows),
            mock.patch.object(u, "IS_LINUX", linux),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)


class ClipboardDispatchTests(_PlatformMixin, unittest.TestCase):
    def _record_pipe(self):
        calls = []

        def fake_pipe(cmd, data):
            calls.append((list(cmd), data))
            return True

        patcher = mock.patch.object(u, "_pipe_to", side_effect=fake_pipe)
        patcher.start()
        self.addCleanup(patcher.stop)
        return calls

    def test_macos_uses_pbcopy(self):
        self.force_platform(macos=True)
        calls = self._record_pipe()
        self.assertTrue(u.copy_to_clipboard("héllo 你好"))
        self.assertEqual(calls[0], (["pbcopy"], "héllo 你好".encode()))

    def test_windows_prefers_win32_api(self):
        self.force_platform(windows=True)
        with mock.patch.object(u, "_windows_set_clipboard", return_value=True) as win:
            self.assertTrue(u.copy_to_clipboard("你好"))
        win.assert_called_once_with("你好")

    def test_linux_prefers_wayland(self):
        self.force_platform(linux=True)
        calls = self._record_pipe()
        with mock.patch.object(u, "have", side_effect=lambda cmd: cmd == "wl-copy"), mock.patch.dict(
            "os.environ", {"WAYLAND_DISPLAY": "wayland-0"}, clear=True
        ):
            self.assertTrue(u.copy_to_clipboard("text"))
        self.assertEqual(calls[0][0], ["wl-copy"])

    def test_linux_without_clipboard_tool_fails_cleanly(self):
        self.force_platform(linux=True)
        with mock.patch.object(u, "have", return_value=False), mock.patch.dict(
            "os.environ", {}, clear=True
        ):
            self.assertFalse(u.copy_to_clipboard("text"))


class EnsureToolTests(_PlatformMixin, unittest.TestCase):
    def test_present_tool_returns_true(self):
        with mock.patch.object(u, "have", return_value=True):
            self.assertTrue(u.ensure_tool("pandoc"))

    def test_linux_missing_tool_prints_hint(self):
        self.force_platform(linux=True)
        error = io.StringIO()
        with mock.patch.object(u, "have", return_value=False), redirect_stderr(error):
            self.assertFalse(u.ensure_tool("pandoc"))
        self.assertIn("apt install pandoc", error.getvalue())

    def test_windows_missing_tool_prints_hint(self):
        self.force_platform(windows=True)
        error = io.StringIO()
        with mock.patch.object(u, "have", return_value=False), redirect_stderr(error):
            self.assertFalse(u.ensure_tool("imagemagick", "magick"))
        self.assertIn("winget", error.getvalue())

    def test_macos_without_brew_fails_cleanly(self):
        self.force_platform(macos=True)
        error = io.StringIO()
        with mock.patch.object(u, "have", return_value=False), redirect_stderr(error):
            self.assertFalse(u.ensure_tool("pngquant"))
        self.assertIn("Homebrew", error.getvalue())


class VcaddPlatformTests(unittest.TestCase):
    def test_fails_cleanly_outside_macos(self):
        error = io.StringIO()
        with mock.patch.object(vcadd.sys, "platform", "win32"), redirect_stderr(error):
            self.assertEqual(vcadd.main(["測試"]), 1)
        self.assertIn("requires macOS", error.getvalue())

    def test_help_remains_available_outside_macos(self):
        with mock.patch.object(vcadd.sys, "platform", "win32"):
            self.assertEqual(vcadd.main(["--help"]), 0)

    def test_appends_to_configured_dictionary(self):
        with TemporaryDirectory(dir=".") as directory:
            dictionary = Path(directory) / "userdata-cht.txt"
            dictionary.write_text("測試 ㄘㄜˋ-ㄕˋ", encoding="utf-8")
            with (
                mock.patch.object(vcadd.sys, "platform", "darwin"),
                mock.patch.object(vcadd, "FILE", dictionary.with_name("missing.txt")),
                mock.patch.dict("os.environ", {"VCADD_DICTIONARY": relpath(dictionary)}),
                mock.patch.object(vcadd, "is_git_repo", return_value=True),
                mock.patch.object(vcadd, "git_sync", return_value=[]) as sync,
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(vcadd.main(["測試", "新詞", "新詞"]), 0)
            repo_dir, synced_dictionary, _ = sync.call_args.args
            self.assertEqual(repo_dir.resolve(), dictionary.parent.resolve())
            self.assertTrue(synced_dictionary.is_absolute())
            self.assertEqual(synced_dictionary.resolve(), dictionary.resolve())
            self.assertEqual(dictionary.read_text(encoding="utf-8"), "測試 ㄘㄜˋ-ㄕˋ\n新詞 ㄒㄧㄣ-ㄘˊ\n")

    def test_reports_denied_dictionary_access(self):
        with TemporaryDirectory() as directory:
            dictionary = Path(directory) / "userdata-cht.txt"
            dictionary.write_text("# User phrases\n", encoding="utf-8")
            original_open = type(dictionary).open

            for denied_mode in ("r", "a"):
                def open_with_denial(path, mode="r", **kwargs):
                    if path == dictionary and mode == denied_mode:
                        raise PermissionError(1, "Operation not permitted", str(path))
                    return original_open(path, mode, **kwargs)

                error = io.StringIO()
                with (
                    self.subTest(mode=denied_mode),
                    mock.patch.object(vcadd.sys, "platform", "darwin"),
                    mock.patch.object(vcadd, "FILE", dictionary),
                    mock.patch.dict("os.environ", {"VCADD_DICTIONARY": ""}),
                    mock.patch.object(type(dictionary), "open", open_with_denial),
                    redirect_stderr(error),
                ):
                    self.assertEqual(vcadd.main(["新詞"]), 1)
                    self.assertIn(str(dictionary), error.getvalue())
                    self.assertIn("VCADD_DICTIONARY", error.getvalue())
                self.assertEqual(dictionary.read_text(encoding="utf-8"), "# User phrases\n")


class GitSyncTests(unittest.TestCase):
    def test_sync_preserves_unrelated_staged_changes(self):
        for ignored in (False, True):
            with (
                self.subTest(ignored=ignored),
                TemporaryDirectory() as directory,
                mock.patch.dict("os.environ", {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}),
            ):
                repo = Path(directory)

                def git(*args):
                    return subprocess.run(
                        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
                    ).stdout.strip()

                git("init")
                git("config", "user.name", "Test Author")
                git("config", "user.email", "author@example.com")
                git("commit", "--allow-empty", "-m", "seed repository")
                dictionary = repo / "userdata-cht.txt"
                dictionary.write_text("# User phrases\n", encoding="utf-8")
                if ignored:
                    (repo / ".gitignore").write_text("userdata-cht.txt\n", encoding="utf-8")
                (repo / "other.txt").write_text("staged separately\n", encoding="utf-8")
                git("add", "other.txt")

                with redirect_stdout(io.StringIO()):
                    u.git_sync(repo, dictionary, "update dictionary")

                self.assertEqual(git("diff", "--cached", "--name-only"), "other.txt")
                self.assertEqual(git("show", "--format=", "--name-only", "HEAD"), "" if ignored else dictionary.name)


if __name__ == "__main__":
    unittest.main()

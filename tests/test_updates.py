"""Test update checks and the installed package's update command."""

import sys
from importlib.metadata import distribution
from pathlib import Path

import pytest
import update_kit

from polytool import charcount


@pytest.fixture
def release_source(monkeypatch, tmp_path):
    monkeypatch.delenv("UPDATE_KIT_REPO_URL", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path / ".update-kit" / "state.json"


def test_interactive_tool_reuses_cached_release(release_source, monkeypatch, capsys):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    requests = []

    def latest_tag(repo, *, timeout, url):
        requests.append(repo)
        return "v999.0.0"

    monkeypatch.setattr(update_kit, "latest_tag", latest_tag)
    for _ in range(2):
        assert charcount.main(["update"]) == 0
        result = capsys.readouterr()
        assert result.out.strip() == "📝 Character count: 6"
        assert "v999.0.0" in result.err
        assert "`polytool update`" in result.err
    assert requests == ["weskao/polytool"]


def test_installed_release_does_not_trigger_hint(release_source, monkeypatch, capsys):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    installed = distribution("polytool").version
    monkeypatch.setattr(update_kit, "latest_tag", lambda *args, **kwargs: f"v{installed}")

    assert charcount.main(["hello"]) == 0
    assert capsys.readouterr().err == ""
    assert release_source.exists()


def test_piped_output_skips_release_check(release_source, monkeypatch, capsys):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    monkeypatch.setattr(update_kit, "latest_tag", lambda *args, **kwargs: "v999.0.0")

    assert charcount.main(["hello"]) == 0
    assert capsys.readouterr().err == ""
    assert not release_source.exists()


def test_update_command_reports_release_lookup_failure(release_source, monkeypatch, capsys):
    def latest_tag(repo, *, url):
        assert url == "https://github.com/weskao/polytool.git"
        raise update_kit.UpdateError("test release lookup failed")

    monkeypatch.setattr(update_kit, "latest_tag", latest_tag)
    commands = {
        entry.name: entry
        for entry in distribution("polytool").entry_points
        if entry.group == "console_scripts"
    }
    assert "polytool" in commands
    assert commands["polytool"].load()(["update"]) == 1
    assert "test release lookup failed" in capsys.readouterr().err

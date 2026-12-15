"""Unit tests for scripts/dev-build-version.py."""

from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "dev-build-version.py"


def load_module():
    spec = importlib.util.spec_from_file_location("dev_build_version", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )


class DevBuildVersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_module()

    def test_resolve_base_prefers_newer_tag(self) -> None:
        self.assertEqual(
            self.mod.resolve_base(("0", "7", "1"), ("0", "15", "0")),
            ("0", "15", "0"),
        )

    def test_resolve_base_compares_numerically_not_lexicographically(self) -> None:
        self.assertEqual(
            self.mod.resolve_base(("0", "9", "5"), ("0", "15", "0")),
            ("0", "15", "0"),
        )

    def test_resolve_base_keeps_newer_version_file(self) -> None:
        self.assertEqual(
            self.mod.resolve_base(("0", "16", "0"), ("0", "15", "0")),
            ("0", "16", "0"),
        )

    def test_resolve_base_falls_back_when_no_tag(self) -> None:
        self.assertEqual(
            self.mod.resolve_base(("0", "15", "0"), None),
            ("0", "15", "0"),
        )

    def test_read_latest_release_tag_ignores_prerelease_and_non_semver_tags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init")
            git(repo, "config", "user.email", "test@example.com")
            git(repo, "config", "user.name", "Test")
            (repo / "README.md").write_text("hi\n", encoding="utf-8")
            git(repo, "add", "README.md")
            git(repo, "commit", "-m", "init")
            for tag in ("v0.9.5", "v0.15.0", "v0.16.0-beta.1", "nightly", "v1.0"):
                git(repo, "tag", tag)

            self.assertEqual(self.mod.read_latest_release_tag(repo), ("0", "15", "0"))

    def test_read_latest_release_tag_returns_none_without_tags_or_git(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plain_dir = Path(tmp)
            self.assertIsNone(self.mod.read_latest_release_tag(plain_dir))

            git(plain_dir, "init")
            self.assertIsNone(self.mod.read_latest_release_tag(plain_dir))


if __name__ == "__main__":
    unittest.main()

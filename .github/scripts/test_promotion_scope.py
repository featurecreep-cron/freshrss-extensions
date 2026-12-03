"""Tests for promotion_scope.py, run against a real throwaway git repository.

Same reasoning as test_bump_versions.py: the script's job is reading git
history, so each test builds main, branches develop, commits, and checks the
answer the Promote workflow's weekly run would act on.

Run: python3 -m unittest discover -s .github/scripts
"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import promotion_scope  # noqa: E402


def run(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


class PromotionScopeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        self._out = tempfile.NamedTemporaryFile(delete=False)
        self._out.close()
        os.chdir(self._tmp.name)
        run("git", "init", "-q", "-b", "main")
        run("git", "config", "user.name", "test")
        run("git", "config", "user.email", "test@example.com")
        run("git", "config", "commit.gpgsign", "false")
        self.write("xExtension-Alpha/metadata.json", '{"version": "0.1.0"}\n')
        self.write("xExtension-Alpha/extension.php", "<?php\n")
        self.write(".github/workflows/ci.yml", "name: CI\n")
        self.commit("feat: initial")
        run("git", "checkout", "-q", "-b", "develop")

    def tearDown(self) -> None:
        os.chdir(self._cwd)
        self._tmp.cleanup()
        os.unlink(self._out.name)
        os.environ.pop("GITHUB_OUTPUT", None)

    # -- helpers ---------------------------------------------------------

    def write(self, path: str, content: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(content)

    def commit(self, message: str) -> None:
        run("git", "add", "-A")
        run("git", "commit", "-q", "-m", message)

    def touched(self) -> str:
        """The value the workflow reads, taken from $GITHUB_OUTPUT itself."""
        os.environ["GITHUB_OUTPUT"] = self._out.name
        self.assertEqual(promotion_scope.main_with(["main", "HEAD"]), 0)
        with open(self._out.name, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        self.assertEqual(len(lines), 1)
        key, _, value = lines[0].partition("=")
        self.assertEqual(key, "extensions_touched")
        return value

    # -- safe to promote on a timer ----------------------------------------

    def test_nothing_new_on_develop(self) -> None:
        self.assertEqual(self.touched(), "false")

    def test_workflow_change_is_not_an_extension_change(self) -> None:
        self.write(".github/workflows/ci.yml", "# bump\n")
        self.commit("chore(deps): bump an action")
        self.assertEqual(self.touched(), "false")

    def test_repository_docs_are_not_an_extension_change(self) -> None:
        self.write("README.md", "words\n")
        self.write("docs/releasing.md", "words\n")
        self.commit("docs: words")
        self.assertEqual(self.touched(), "false")

    def test_a_root_file_named_like_an_extension_is_not_one(self) -> None:
        self.write("xExtension-notes.txt", "words\n")
        self.commit("docs: notes")
        self.assertEqual(self.touched(), "false")

    # -- needs a person ----------------------------------------------------

    def test_extension_code_blocks(self) -> None:
        self.write("xExtension-Alpha/extension.php", "// change\n")
        self.commit("fix: alpha")
        self.assertEqual(self.touched(), "true")

    def test_extension_markdown_blocks_although_it_needs_no_bump(self) -> None:
        self.write("xExtension-Alpha/README.md", "words\n")
        self.commit("docs: alpha")
        self.assertEqual(self.touched(), "true")

    def test_hand_set_version_blocks_although_it_needs_no_bump(self) -> None:
        with open("xExtension-Alpha/metadata.json", "w", encoding="utf-8") as handle:
            handle.write('{"version": "1.0.0"}\n')
        self.commit("chore: alpha 1.0.0")
        self.assertEqual(self.touched(), "true")

    def test_new_extension_blocks(self) -> None:
        self.write("xExtension-Gamma/extension.php", "<?php\n")
        self.commit("feat: gamma")
        self.assertEqual(self.touched(), "true")

    def test_removed_extension_blocks(self) -> None:
        run("git", "rm", "-q", "-r", "xExtension-Alpha")
        self.commit("feat!: drop alpha")
        self.assertEqual(self.touched(), "true")

    def test_one_extension_change_among_ci_changes_blocks(self) -> None:
        self.write(".github/workflows/ci.yml", "# bump\n")
        self.commit("chore(deps): bump an action")
        self.write("xExtension-Alpha/extension.php", "// change\n")
        self.commit("fix: alpha")
        self.write("README.md", "words\n")
        self.commit("docs: words")
        self.assertEqual(self.touched(), "true")

    # -- failing closed ----------------------------------------------------

    def test_unknown_ref_raises_instead_of_answering(self) -> None:
        with self.assertRaises(subprocess.CalledProcessError):
            promotion_scope.main_with(["no-such-ref", "HEAD"])

    def test_wrong_usage_is_an_error(self) -> None:
        self.assertEqual(promotion_scope.main_with(["main"]), 2)


if __name__ == "__main__":
    unittest.main()

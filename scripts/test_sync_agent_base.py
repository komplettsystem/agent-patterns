"""Tests for sync-agent-base.py on a temporary projects root."""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync-agent-base.py")

OLD_BASE = "# Agent Guidelines\n\n## 1. Rule one\n\nText one.\n"
NEW_BASE = "# Agent Guidelines\n\n## 1. Rule one\n\nText one.\n\nA new paragraph.\n"
PROJECT = "\n---\n\n## Project-Specific Guidelines\n\nProject rules stay.\n"


class SyncAgentBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.base = os.path.join(self.root, "AGENT-BASE.md")
        with open(self.base, "w") as f:
            f.write(NEW_BASE)

    def tearDown(self):
        self.tmp.cleanup()

    def repo(self, name, agents_md):
        path = os.path.join(self.root, name)
        os.makedirs(path)
        if agents_md is not None:
            with open(os.path.join(path, "AGENTS.md"), "w") as f:
                f.write(agents_md)
        return os.path.join(path, "AGENTS.md")

    def run_script(self, *args):
        return subprocess.run([sys.executable, SCRIPT, "--root", self.root, "--base", self.base, *args],
                              capture_output=True, text=True)

    def read(self, path):
        with open(path) as f:
            return f.read()

    def test_up_to_date_is_left_alone(self):
        path = self.repo("fresh", NEW_BASE + PROJECT)
        out = self.run_script("--apply")
        self.assertIn("fresh: up to date", out.stdout)
        self.assertEqual(self.read(path), NEW_BASE + PROJECT)

    def test_dry_run_reports_but_does_not_write(self):
        path = self.repo("stale", OLD_BASE + PROJECT)
        out = self.run_script()
        self.assertIn("stale: would update (+2 lines)", out.stdout)
        self.assertEqual(self.read(path), OLD_BASE + PROJECT)

    def test_apply_replaces_base_and_keeps_project_section(self):
        path = self.repo("stale", OLD_BASE + PROJECT)
        out = self.run_script("--apply")
        self.assertIn("stale: updated (+2 lines)", out.stdout)
        self.assertEqual(self.read(path), NEW_BASE.rstrip("\n") + "\n" + PROJECT)

    def test_local_edits_are_never_overwritten(self):
        local = OLD_BASE + "\nA local note only this repo has.\n"
        path = self.repo("custom", local + PROJECT)
        out = self.run_script("--apply")
        self.assertIn("custom: skipped, local edits would be lost", out.stdout)
        self.assertIn("A local note only this repo has.", out.stdout)
        self.assertEqual(self.read(path), local + PROJECT)

    def test_reworded_line_updates_when_copy_matches_a_committed_base(self):
        # The base lives in a git repo; the copy equals an older committed version, so the
        # changed line is the base's own old wording, not a local edit.
        subprocess.run(["git", "init", "-q", self.root], check=True)
        reworded = NEW_BASE.replace("Text one.", "Text one, reworded.")
        with open(self.base, "w") as f:
            f.write(NEW_BASE)
        subprocess.run(["git", "-C", self.root, "add", "AGENT-BASE.md"], check=True)
        subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base"],
                       check=True)
        with open(self.base, "w") as f:
            f.write(reworded)
        path = self.repo("plain", NEW_BASE + PROJECT)
        local = self.repo("custom", NEW_BASE + "\nA local note.\n" + PROJECT)
        out = self.run_script("--apply")
        self.assertIn("plain: updated", out.stdout)
        self.assertEqual(self.read(path), reworded.rstrip("\n") + "\n" + PROJECT)
        self.assertIn("custom: skipped, local edits would be lost", out.stdout)

    def test_missing_project_section_is_skipped(self):
        path = self.repo("odd", "# Just a file\n")
        out = self.run_script("--apply")
        self.assertIn("odd: skipped, no Project-Specific section", out.stdout)
        self.assertEqual(self.read(path), "# Just a file\n")

    def test_dirs_without_agents_md_are_ignored(self):
        self.repo("notarepo", None)
        out = self.run_script()
        self.assertNotIn("notarepo", out.stdout)

    LINKED = ("# Agent Guidelines\n\nFor code, also load [AGENT-CODING.md](AGENT-CODING.md) and "
              "[the loop](RESEARCH-LOOP.md#steps). See [other](OTHER.md) and [web](https://x.org/a.md).\n")

    def checkout(self, where):
        """An agent-patterns checkout with two of the files the base links to."""
        os.makedirs(where)
        for name in ("AGENT-CODING.md", "RESEARCH-LOOP.md"):
            with open(os.path.join(where, name), "w") as f:
                f.write("x\n")
        return where

    def test_links_to_sibling_files_point_to_the_checkout_beside_the_project(self):
        with open(self.base, "w") as f:
            f.write(self.LINKED)
        path = self.repo("proj", "# Agent Guidelines\n" + PROJECT)
        beside = self.checkout(os.path.join(self.root, "agent-patterns"))
        self.run_script("--apply", "--standards", beside)
        text = self.read(path)
        self.assertIn("[AGENT-CODING.md](../agent-patterns/AGENT-CODING.md)", text)
        self.assertIn("[the loop](../agent-patterns/RESEARCH-LOOP.md#steps)", text)
        self.assertIn("[other](OTHER.md)", text)  # not a file of agent-patterns: left as it is
        self.assertIn("[web](https://x.org/a.md)", text)
        self.assertIn("Project rules stay.", text)

    def test_without_a_checkout_beside_the_project_the_links_point_to_github(self):
        with open(self.base, "w") as f:
            f.write(self.LINKED)
        path = self.repo("proj", "# Agent Guidelines\n" + PROJECT)
        elsewhere = self.checkout(os.path.join(self.root, "somewhere", "agent-patterns"))
        self.run_script("--apply", "--standards", elsewhere)
        text = self.read(path)
        self.assertIn("[AGENT-CODING.md](https://github.com/komplettsystem/agent-patterns/blob/main/AGENT-CODING.md)", text)
        self.assertIn("(https://github.com/komplettsystem/agent-patterns/blob/main/RESEARCH-LOOP.md#steps)", text)

    def test_a_second_run_finds_the_rewritten_copy_up_to_date(self):
        with open(self.base, "w") as f:
            f.write(self.LINKED)
        self.repo("proj", "# Agent Guidelines\n" + PROJECT)
        beside = self.checkout(os.path.join(self.root, "agent-patterns"))
        self.run_script("--apply", "--standards", beside)
        out = self.run_script("--apply", "--standards", beside)
        self.assertIn("proj: up to date", out.stdout)

    def test_the_standards_repo_itself_keeps_its_relative_links(self):
        with open(self.base, "w") as f:
            f.write(self.LINKED)
        beside = self.checkout(os.path.join(self.root, "agent-patterns"))
        path = os.path.join(beside, "AGENTS.md")
        with open(path, "w") as f:
            f.write("# Agent Guidelines\n" + PROJECT)
        self.run_script("--apply", "--standards", beside)
        self.assertIn("[AGENT-CODING.md](AGENT-CODING.md)", self.read(path))


if __name__ == "__main__":
    unittest.main()

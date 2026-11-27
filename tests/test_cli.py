"""명령어 단위 통합 테스트 (평가표 '결과물/구현 확인' 항목 대응)."""

import ast
import io
import re
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

from minigit.cli import MiniGitCLI, run_repl
from minigit.repository import Repository

HASH_IN_COMMIT_OUTPUT = re.compile(r"^\[\S+ ([0-9a-f]{7})\] ")


class FakeClock:
    """1분씩 증가하는 가짜 시계 (재현 가능한 timestamp)."""

    def __init__(self):
        self.now = datetime(2024, 1, 15, 9, 0, 0)

    def __call__(self):
        current = self.now
        self.now += timedelta(minutes=1)
        return current


class CLITestCase(unittest.TestCase):
    def setUp(self):
        self.cli = MiniGitCLI(Repository(clock=FakeClock()))

    def run_cmd(self, line):
        return self.cli.execute(line)

    def commit(self, message):
        output = self.run_cmd(f'commit "{message}"')
        match = HASH_IN_COMMIT_OUTPUT.match(output)
        self.assertIsNotNone(match, output)
        return match.group(1)

    def build_sample(self):
        """예시 시나리오: main에 c1, feature에 c2, main에 c3."""
        self.run_cmd('init "Alice"')
        c1 = self.commit("Initial commit")
        self.run_cmd("branch feature")
        self.run_cmd("switch feature")
        c2 = self.commit("Add login feature")
        self.run_cmd("switch main")
        c3 = self.commit("Add payment feature")
        return c1, c2, c3


class RepositoryCommandsTest(CLITestCase):
    def test_init_sets_main_head_and_user(self):
        output = self.run_cmd('INIT "Alice Kim"')
        self.assertIn("Current branch: main", output)
        self.assertIn("Current user: Alice Kim", output)
        self.assertEqual(self.cli.repo.head, "main")
        self.assertEqual(self.cli.repo.branches, {"main": None})

    def test_commands_are_case_insensitive(self):
        self.assertIn("Initialized", self.run_cmd("InIt bob"))
        self.assertIn("[main", self.run_cmd("CoMmIt first"))

    def test_command_before_init_is_rejected(self):
        self.assertIn("INIT", self.run_cmd("commit hi"))

    def test_reinit_changes_user_but_keeps_history(self):
        c1, _, c3 = self.build_sample()
        self.assertIn("Reinitialized", self.run_cmd('init "Bob"'))
        c4 = self.commit("Bob work")
        self.assertEqual(self.cli.repo.commits[c4].author, "Bob")
        self.assertEqual(self.cli.repo.commits[c4].parents, (c3,))
        self.assertIn(c1, self.cli.repo.commits)

    def test_branch_switch_commit_moves_only_that_branch(self):
        c1, c2, c3 = self.build_sample()
        repo = self.cli.repo
        self.assertEqual(repo.branches["feature"], c2)
        self.assertEqual(repo.branches["main"], c3)
        self.assertEqual(repo.commits[c2].parents, (c1,))
        self.assertEqual(repo.commits[c3].parents, (c1,))

    def test_branch_errors(self):
        self.build_sample()
        self.assertEqual(self.run_cmd("switch nope"), "Unknown branch: nope")
        self.assertEqual(self.run_cmd("branch feature"), "Branch already exists: feature")
        self.assertEqual(self.run_cmd("branch"), "Invalid args")

    def test_unquoted_multiword_message_is_invalid(self):
        self.run_cmd("init alice")
        self.assertEqual(self.run_cmd("commit Add login"), "Invalid args")
        self.assertEqual(self.run_cmd('commit "unclosed'), "Invalid args")

    def test_hashes_are_unique_even_for_same_message(self):
        self.run_cmd("init alice")
        hashes = {self.commit("same message") for _ in range(2000)}
        self.assertEqual(len(hashes), 2000)


class LogTest(CLITestCase):
    def test_log_prints_parents_before_children(self):
        commits = self.build_sample()
        output = self.run_cmd("log")
        positions = [output.index(h) for h in commits]
        self.assertLess(positions[0], positions[1])
        self.assertLess(positions[0], positions[2])
        self.assertIn("Alice", output)
        self.assertIn("2024-01-15 09:00:00", output)

    def test_log_sort_by_date_and_author(self):
        self.run_cmd("init Charlie")
        c1 = self.commit("one")
        self.run_cmd("init alice")
        c2 = self.commit("two")
        self.run_cmd("init Bob")
        c3 = self.commit("three")
        self.run_cmd("init Alice")
        c4 = self.commit("four")

        by_date = self.run_cmd("log --sort-by=date")
        self.assertEqual(re.findall(r"commit (\w{7})", by_date), [c1, c2, c3, c4])
        by_author = self.run_cmd("LOG --SORT-BY=author")
        # alice(c2), Alice(c4) 동률은 시간순 유지(안정 정렬) → Bob → Charlie
        self.assertEqual(re.findall(r"commit (\w{7})", by_author), [c2, c4, c3, c1])

    def test_log_invalid_option(self):
        self.build_sample()
        self.assertEqual(self.run_cmd("log --sort-by=size"), "Invalid args")
        self.assertEqual(self.run_cmd("log extra"), "Invalid args")

    def test_log_empty(self):
        self.run_cmd("init a")
        self.assertEqual(self.run_cmd("log"), "No commits yet.")


class PathAndAncestorsTest(CLITestCase):
    def test_path_between_siblings_goes_through_common_parent(self):
        c1, c2, c3 = self.build_sample()
        self.assertEqual(self.run_cmd(f"path {c2} {c3}"), f"Path: {c2} -> {c1} -> {c3} (2 edges)")

    def test_path_accepts_branch_names_and_prefix(self):
        c1, c2, c3 = self.build_sample()
        self.assertEqual(self.run_cmd(f"path {c1[:4]} main"), f"Path: {c1} -> {c3} (1 edges)")

    def test_no_path_between_separate_roots(self):
        self.run_cmd("init alice")
        self.run_cmd("branch orphan")  # 커밋 전에 만든 브랜치 → 별도 루트
        c1 = self.commit("main root")
        self.run_cmd("switch orphan")
        c2 = self.commit("orphan root")
        self.assertEqual(self.run_cmd(f"path {c1} {c2}"), "No path")

    def test_path_unknown_commit(self):
        self.build_sample()
        self.assertEqual(self.run_cmd("path zzzzzzz main"), "Unknown commit: zzzzzzz")
        self.assertEqual(self.run_cmd("path main"), "Invalid args")

    def test_ancestors_lists_all(self):
        c1, c2, c3 = self.build_sample()
        c4 = self.commit("More payment")
        output = self.run_cmd(f"ancestors {c4}")
        self.assertIn(c3, output)
        self.assertIn(c1, output)
        self.assertNotIn(c2, output)
        self.assertIn("(2)", output)

    def test_ancestors_of_root(self):
        c1, _, _ = self.build_sample()
        self.assertIn("No ancestors", self.run_cmd(f"ancestors {c1}"))

    def test_ancestors_of_merge_commit_without_duplicates(self):
        """보너스 MERGE 명령은 없지만, 부모 2개 커밋이 생겨도 조상 탐색이 맞는지 확인."""
        c1, c2, c3 = self.build_sample()
        repo = self.cli.repo
        merge = repo.commit("merge")
        merged = replace(merge, hash="abcdef0", parents=(merge.hash, c2))
        repo._store(merged)
        output = self.run_cmd("ancestors abcdef0")
        for h in (merge.hash, c1, c2, c3):
            self.assertEqual(output.count(h), 1)


class SearchTest(CLITestCase):
    def test_search_keyword_uses_lowercase_tokens(self):
        _, c2, _ = self.build_sample()
        self.assertEqual(self.run_cmd('search "LOGIN"'), f"Found 1 commit:\n- {c2}: Add login feature (Alice)")
        self.assertIn("Found 2 commits", self.run_cmd("search feature"))
        self.assertEqual(self.run_cmd("search nothing"), "No commits found.")

    def test_search_author(self):
        self.build_sample()
        self.run_cmd('init "Bob Lee"')
        c4 = self.commit("bob change")
        self.assertIn("Found 3 commits", self.run_cmd("search --author=alice"))
        self.assertEqual(self.run_cmd('search --author="Bob Lee"'), f"Found 1 commit:\n- {c4}: bob change (Bob Lee)")
        self.assertEqual(self.run_cmd("search --author="), "Invalid args")

    def test_search_is_served_by_index_not_scan(self):
        self.build_sample()
        self.assertIn("login", self.cli.repo.index._keywords)
        self.assertIn("alice", self.cli.repo.index._authors)


class ReplTest(unittest.TestCase):
    def test_repl_loops_until_exit(self):
        stdin = io.StringIO('init alice\ncommit "hello world"\nunknown\nquit\ncommit never\n')
        stdout = io.StringIO()
        run_repl(stdin, stdout, interactive=False)
        text = stdout.getvalue()
        self.assertIn("mini-git> init alice", text)
        self.assertIn("Unknown command: unknown", text)
        self.assertTrue(text.endswith("Bye.\n"))
        self.assertNotIn("never]", text)


class ConstraintTest(unittest.TestCase):
    def test_no_builtin_sort_in_source(self):
        source_dir = Path(__file__).resolve().parent.parent / "minigit"
        for path in source_dir.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                self.assertFalse(isinstance(func, ast.Name) and func.id == "sorted", path.name)
                self.assertFalse(isinstance(func, ast.Attribute) and func.attr == "sort", path.name)


if __name__ == "__main__":
    unittest.main()

"""REPL과 명령 파싱/출력. 도메인 로직은 Repository에 위임한다."""

import shlex
from typing import Callable, Optional, TextIO

from minigit.models import Commit
from minigit.repository import MiniGitError, Repository

PROMPT = "mini-git> "
EXIT_COMMANDS = {"exit", "quit"}
SORT_OPTION = "--sort-by="
AUTHOR_OPTION = "--author="
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

HELP_TEXT = """Commands (case-insensitive, quote arguments that contain spaces):
  INIT <user_name>              initialize repository (run again to change user)
  BRANCH <branch_name>          create a branch at the current HEAD commit
  SWITCH <branch_name>          move HEAD to the branch
  COMMIT <message>              create a commit on the current branch
  LOG                           list commits, parents always before children
  LOG --sort-by=date|author     list commits sorted by date or author
  PATH <commit1> <commit2>      shortest path between two commits
  ANCESTORS <commit_hash>       list every ancestor of the commit
                                (commit = full hash, 4+ char prefix, HEAD or branch name)
  SEARCH <keyword>              commits whose message contains the keyword
  SEARCH --author=<name>        commits written by the author
  HELP                          show this help
  EXIT | QUIT                   leave mini-git"""


class MiniGitCLI:
    """명령 한 줄을 파싱 → 실행 → 결과 문자열로 바꾸는 계층."""

    def __init__(self, repo: Optional[Repository] = None) -> None:
        self.repo = repo or Repository()
        self._handlers: dict[str, Callable[[list[str]], str]] = {
            "init": self._cmd_init,
            "branch": self._cmd_branch,
            "switch": self._cmd_switch,
            "commit": self._cmd_commit,
            "log": self._cmd_log,
            "path": self._cmd_path,
            "ancestors": self._cmd_ancestors,
            "search": self._cmd_search,
            "help": lambda args: HELP_TEXT,
        }

    def execute(self, line: str) -> str:
        """명령 한 줄을 실행하고 출력할 문자열을 돌려준다 (빈 줄이면 빈 문자열)."""
        try:
            tokens = shlex.split(line)
        except ValueError:
            return "Invalid args"
        if not tokens:
            return ""
        command, args = tokens[0].lower(), tokens[1:]
        handler = self._handlers.get(command)
        if handler is None:
            return f"Unknown command: {tokens[0]} (type HELP)"
        try:
            return handler(args)
        except MiniGitError as error:
            return str(error)

    # ------------------------------------------------------------------ 명령 핸들러
    def _cmd_init(self, args: list[str]) -> str:
        user_name = _single_arg(args)
        reinitialized = self.repo.init(user_name)
        title = "Reinitialized existing repository." if reinitialized else "Initialized repository."
        return f"{title}\nCurrent branch: {self.repo.head}\nCurrent user: {self.repo.user}"

    def _cmd_branch(self, args: list[str]) -> str:
        name = _single_arg(args)
        self.repo.create_branch(name)
        return f"Created branch: {name}"

    def _cmd_switch(self, args: list[str]) -> str:
        name = _single_arg(args)
        self.repo.switch(name)
        return f"Switched to branch: {name}"

    def _cmd_commit(self, args: list[str]) -> str:
        message = _single_arg(args)
        new_commit = self.repo.commit(message)
        return f"[{new_commit.branch} {new_commit.hash}] {new_commit.message}"

    def _cmd_log(self, args: list[str]) -> str:
        if not args:
            commits = self.repo.log()
        elif len(args) == 1 and args[0].lower().startswith(SORT_OPTION):
            commits = self.repo.log_sorted(args[0][len(SORT_OPTION):].lower())
        else:
            raise MiniGitError("Invalid args")
        if not commits:
            return "No commits yet."
        return "\n".join(self._format_commit(c) for c in commits)

    def _cmd_path(self, args: list[str]) -> str:
        if len(args) != 2:
            raise MiniGitError("Invalid args")
        path = self.repo.path(args[0], args[1])
        if path is None:
            return "No path"
        return f"Path: {' -> '.join(path)} ({len(path) - 1} edges)"

    def _cmd_ancestors(self, args: list[str]) -> str:
        ref = _single_arg(args)
        ancestors = self.repo.ancestors(ref)
        if not ancestors:
            return f"No ancestors: {self.repo.resolve(ref)} is a root commit."
        lines = [f"Ancestors of {self.repo.resolve(ref)} ({len(ancestors)}):"]
        lines += [f"- {c.hash}: {c.message} ({c.author})" for c in ancestors]
        return "\n".join(lines)

    def _cmd_search(self, args: list[str]) -> str:
        query = _single_arg(args)
        if query.lower().startswith(AUTHOR_OPTION):
            author = query[len(AUTHOR_OPTION):]
            if not author.strip():
                raise MiniGitError("Invalid args")
            results = self.repo.search_author(author)
        else:
            results = self.repo.search_keyword(query)
        if not results:
            return "No commits found."
        noun = "commit" if len(results) == 1 else "commits"
        lines = [f"Found {len(results)} {noun}:"]
        lines += [f"- {c.hash}: {c.message} ({c.author})" for c in results]
        return "\n".join(lines)

    # ------------------------------------------------------------------ 출력 포맷
    def _format_commit(self, item: Commit) -> str:
        """커밋 hash / author / timestamp / message / 부모를 식별 가능하게 출력한다."""
        header = f"commit {item.hash} ({item.author}, {item.timestamp.strftime(TIME_FORMAT)}) [{item.branch}]"
        refs = self.repo.refs_for(item.hash)
        if refs:
            labels = [f"HEAD -> {name}" if name == self.repo.head else name for name in refs]
            header += f"  <- {', '.join(labels)}"
        parents = ", ".join(item.parents) if item.parents else "(root)"
        return f"{header}\n    parent: {parents}\n    {item.message}"


def _single_arg(args: list[str]) -> str:
    """인자가 정확히 1개여야 하는 명령용. 공백이 있는 값은 따옴표로 묶어야 1개가 된다."""
    if len(args) != 1:
        raise MiniGitError("Invalid args")
    return args[0]


def _read_line(stdin: TextIO, stdout: TextIO, interactive: bool) -> Optional[str]:
    """한 줄을 읽는다. 터미널이면 input()(방향키 편집 지원), 파이프면 입력을 프롬프트와 함께 에코. EOF면 None."""
    if interactive:
        try:
            return input(PROMPT)
        except EOFError:
            stdout.write("\n")
            return None
    line = stdin.readline()
    if not line:
        return None
    line = line.rstrip("\n")
    stdout.write(f"{PROMPT}{line}\n")
    return line


def run_repl(stdin: TextIO, stdout: TextIO, interactive: bool = True) -> None:
    """mini-git> 프롬프트에서 입력 → 실행 → 출력을 exit/quit(또는 EOF)까지 반복한다."""
    cli = MiniGitCLI()
    while True:
        line = _read_line(stdin, stdout, interactive)
        if line is None:
            break
        if line.strip().lower() in EXIT_COMMANDS:
            stdout.write("Bye.\n")
            break
        output = cli.execute(line)
        if output:
            stdout.write(output + "\n")
        stdout.flush()

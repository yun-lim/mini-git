"""저장소 상태(커밋/브랜치/HEAD/사용자)와 명령별 도메인 로직."""

import hashlib
from datetime import datetime
from typing import Callable, Optional

from minigit import graph
from minigit.index import InvertedIndex
from minigit.models import Commit
from minigit.sorting import merge_sort

HASH_LENGTH = 7
MIN_PREFIX_LENGTH = 4
DEFAULT_BRANCH = "main"


class MiniGitError(Exception):
    """사용자에게 그대로 보여줄 에러 메시지를 담는 예외."""


class Repository:
    """Mini Git 저장소.

    책임 분리:
        - commits: hash -> Commit 해시맵. 커밋 조회를 평균 O(1)로 만든다(커밋 저장소).
        - children: hash -> 자식 hash 목록. 부모 링크의 역방향(LOG/PATH용 인접 리스트).
        - branches: 브랜치 이름 -> 가리키는 커밋 hash(커밋 전이면 None). 브랜치는 포인터일 뿐이다.
        - head: 현재 체크아웃된 브랜치 이름. 커밋은 head 브랜치 위에 쌓인다.
        - user: 커밋 author로 기록될 현재 사용자.
        - index: 검색용 역색인(keyword/author).
    """

    def __init__(self, clock: Callable[[], datetime] = datetime.now) -> None:
        self._clock = clock
        self.user: Optional[str] = None
        self.head: Optional[str] = None
        self.branches: dict[str, Optional[str]] = {}
        self.commits: dict[str, Commit] = {}
        self.children: dict[str, list[str]] = {}
        self.creation_order: list[str] = []
        self.index = InvertedIndex()

    # ------------------------------------------------------------------ 상태 관리
    @property
    def is_initialized(self) -> bool:
        return self.user is not None

    def _require_init(self) -> None:
        if not self.is_initialized:
            raise MiniGitError("Not a repository. Run INIT <user_name> first.")

    def init(self, user_name: str) -> bool:
        """저장소를 초기화한다: main 브랜치 생성, HEAD=main, 현재 사용자 설정.

        이미 초기화된 저장소에서 다시 호출하면(git의 "Reinitialized"처럼)
        커밋/브랜치/HEAD는 그대로 두고 현재 사용자만 바꾼다. True면 재초기화.
        """
        if not user_name.strip():
            raise MiniGitError("Invalid args")
        reinitialized = self.is_initialized
        self.user = user_name.strip()
        if not reinitialized:
            self.branches = {DEFAULT_BRANCH: None}
            self.head = DEFAULT_BRANCH
        return reinitialized

    @property
    def head_commit(self) -> Optional[str]:
        """HEAD 브랜치가 가리키는 커밋 hash (아직 커밋이 없으면 None)."""
        self._require_init()
        return self.branches[self.head]

    def create_branch(self, name: str) -> None:
        """현재 HEAD 커밋을 가리키는 새 브랜치를 만든다 (HEAD는 이동하지 않음)."""
        self._require_init()
        if not name or any(ch.isspace() for ch in name):
            raise MiniGitError("Invalid args")
        if name in self.branches:
            raise MiniGitError(f"Branch already exists: {name}")
        self.branches[name] = self.head_commit

    def switch(self, name: str) -> None:
        """HEAD를 지정한 브랜치로 옮긴다."""
        self._require_init()
        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")
        self.head = name

    def commit(self, message: str) -> Commit:
        """현재 HEAD 커밋을 부모로 하는 새 커밋을 만들고 브랜치/역색인을 갱신한다."""
        self._require_init()
        if not message.strip():
            raise MiniGitError("Invalid args")
        parent = self.head_commit
        parents = (parent,) if parent else ()
        seq = len(self.creation_order)
        timestamp = self._clock()
        new_commit = Commit(
            hash=self._new_hash(seq, parents, message, timestamp),
            message=message,
            author=self.user,
            timestamp=timestamp,
            parents=parents,
            seq=seq,
            branch=self.head,
        )
        self._store(new_commit)
        self.branches[self.head] = new_commit.hash
        return new_commit

    def _store(self, new_commit: Commit) -> None:
        """커밋을 해시맵/인접 리스트/역색인에 한 번에 등록한다.

        새 커밋은 기존 커밋만 부모로 가리키므로(뒤로 가는 간선 없음) 사이클이 생길 수 없다.
        """
        self.commits[new_commit.hash] = new_commit
        self.children[new_commit.hash] = []
        for parent in new_commit.parents:
            self.children[parent].append(new_commit.hash)
        self.creation_order.append(new_commit.hash)
        self.index.add(new_commit.hash, new_commit.message, new_commit.author)

    def _new_hash(self, seq: int, parents: tuple, message: str, timestamp: datetime) -> str:
        """커밋 내용 + 생성 순번으로 SHA-1을 만들고 앞 7자리를 쓴다.

        seq(증가 카운터)가 입력에 들어가므로 같은 메시지를 반복 커밋해도 값이 달라지고,
        그래도 7자리가 기존 hash와 겹치면 salt를 올려 다시 계산해 세션 내 유일성을 보장한다.
        """
        salt = 0
        while True:
            raw = f"{seq}|{','.join(parents)}|{self.user}|{message}|{timestamp.isoformat()}|{salt}"
            candidate = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:HASH_LENGTH]
            if candidate not in self.commits:
                return candidate
            salt += 1

    # ------------------------------------------------------------------ 조회
    def resolve(self, ref: str) -> str:
        """참조를 커밋 hash로 바꾼다.

        우선순위: 전체 hash → HEAD → 브랜치 이름 → 4자 이상 고유 hash 접두어.
        """
        self._require_init()
        if ref in self.commits:
            return ref
        named = self.head_commit if ref.upper() == "HEAD" else self.branches.get(ref)
        if named is not None:
            return named
        if len(ref) >= MIN_PREFIX_LENGTH:
            matches = [h for h in self.creation_order if h.startswith(ref)]
            if len(matches) == 1:
                return matches[0]
            if len(matches) > 1:
                raise MiniGitError(f"Ambiguous commit: {ref}")
        raise MiniGitError(f"Unknown commit: {ref}")

    def refs_for(self, commit_hash: str) -> list[str]:
        """해당 커밋을 가리키는 브랜치 이름 목록 (HEAD 브랜치 먼저)."""
        refs = [name for name, target in self.branches.items() if target == commit_hash]
        if self.head in refs:
            refs.remove(self.head)
            refs.insert(0, self.head)
        return refs

    # ------------------------------------------------------------------ 그래프 탐색용 이웃 함수
    def parents_of(self, commit_hash: str) -> tuple[str, ...]:
        return self.commits[commit_hash].parents

    def children_of(self, commit_hash: str) -> list[str]:
        return self.children[commit_hash]

    def undirected_neighbors(self, commit_hash: str) -> list[str]:
        """부모-자식 연결을 무방향 간선으로 본 이웃 목록 (PATH용)."""
        return list(self.parents_of(commit_hash)) + self.children_of(commit_hash)

    # ------------------------------------------------------------------ 명령
    def log(self) -> list[Commit]:
        """부모가 항상 자식보다 먼저 나오는 위상 정렬 순서의 커밋 목록."""
        self._require_init()
        order = graph.topological_order(self.creation_order, self.parents_of, self.children_of)
        return [self.commits[h] for h in order]

    def log_sorted(self, sort_by: str) -> list[Commit]:
        """date 또는 author 기준으로 병합 정렬한 커밋 목록.

        - date: (timestamp, seq) — 같은 시각이면 먼저 만든 커밋이 앞.
        - author: 작성자 이름(대소문자 무시) — 같은 작성자 안에서는 시간순.
          입력이 이미 시간순이고 병합 정렬이 안정 정렬이라 동률일 때 시간순이 유지된다.
        """
        self._require_init()
        commits = [self.commits[h] for h in self.creation_order]
        if sort_by == "date":
            return merge_sort(commits, key=lambda c: (c.timestamp, c.seq))
        if sort_by == "author":
            return merge_sort(commits, key=lambda c: c.author.lower())
        raise MiniGitError("Invalid args")

    def path(self, ref_a: str, ref_b: str) -> Optional[list[str]]:
        """두 커밋 사이 무방향 최단 경로(사전순 최소). 없으면 None."""
        source, target = self.resolve(ref_a), self.resolve(ref_b)
        return graph.shortest_path(source, target, self.undirected_neighbors)

    def ancestors(self, ref: str) -> list[Commit]:
        """부모 방향으로 도달 가능한 모든 조상 (가까운 순, 자기 자신 제외)."""
        start = self.resolve(ref)
        order = graph.bfs_order(start, self.parents_of)
        return [self.commits[h] for h in order[1:]]

    def search_keyword(self, keyword: str) -> list[Commit]:
        """역색인으로 키워드를 포함한 커밋을 찾는다."""
        self._require_init()
        return [self.commits[h] for h in self.index.search_keyword(keyword)]

    def search_author(self, author: str) -> list[Commit]:
        """역색인으로 작성자의 커밋을 찾는다."""
        self._require_init()
        return [self.commits[h] for h in self.index.search_author(author)]

"""커밋 노드 정의."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Commit:
    """커밋 그래프의 노드 하나.

    Attributes:
        hash: 세션 내에서 유일한 7자리 16진수 식별자.
        message: 커밋 메시지.
        author: 작성자 이름.
        timestamp: 생성 시각.
        parents: 부모 커밋 hash 목록 (첫 커밋은 빈 튜플, 일반 커밋은 1개).
        seq: 생성 순서(0부터 증가). 정렬 동률 처리·탐색 순서 고정에 쓴다.
        branch: 커밋이 만들어질 때 HEAD가 있던 브랜치 이름.
    """

    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple[str, ...] = field(default_factory=tuple)
    seq: int = 0
    branch: str = ""

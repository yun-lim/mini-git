"""역색인(Inverted Index).

"단어 -> 그 단어를 가진 커밋 hash 목록"을 미리 만들어 두면,
검색할 때 모든 커밋을 훑지(O(N)) 않고 해시맵 조회 한 번(평균 O(1))으로
후보 목록을 바로 얻는다. 결과 출력까지 포함하면 O(결과 개수 k).
"""

import string

_PUNCTUATION = string.punctuation + "“”‘’"


def tokenize(text: str) -> list[str]:
    """공백으로 나누고 소문자로 정규화한 토큰 목록 (앞뒤 문장부호 제거, 중복 제거)."""
    tokens = []
    seen = set()
    for raw in text.split():
        token = raw.lower().strip(_PUNCTUATION)
        if token and token not in seen:
            seen.add(token)
            tokens.append(token)
    return tokens


def normalize_author(name: str) -> str:
    """작성자 검색은 대소문자/앞뒤 공백을 무시한다."""
    return name.strip().lower()


class InvertedIndex:
    """keyword -> [hash], author -> [hash] 두 종류의 색인을 관리한다.

    posting 리스트는 커밋 생성 순서대로 append 되므로 별도 정렬 없이
    검색 결과가 시간순으로 나온다.
    """

    def __init__(self) -> None:
        self._keywords: dict[str, list[str]] = {}
        self._authors: dict[str, list[str]] = {}

    def add(self, commit_hash: str, message: str, author: str) -> None:
        """커밋 1개를 색인에 반영한다. COMMIT 직후 Repository가 호출한다."""
        for token in tokenize(message):
            self._keywords.setdefault(token, []).append(commit_hash)
        self._authors.setdefault(normalize_author(author), []).append(commit_hash)

    def search_keyword(self, query: str) -> list[str]:
        """query의 모든 토큰을 포함하는 커밋 hash 목록 (여러 단어면 AND 교집합)."""
        tokens = tokenize(query)
        if not tokens:
            return []
        result = list(self._keywords.get(tokens[0], []))
        for token in tokens[1:]:
            allowed = set(self._keywords.get(token, []))
            result = [h for h in result if h in allowed]
        return result

    def search_author(self, author: str) -> list[str]:
        """해당 작성자의 커밋 hash 목록."""
        return list(self._authors.get(normalize_author(author), []))

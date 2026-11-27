# Mini Git

Git의 핵심 구조(커밋 그래프 DAG, 브랜치 포인터, HEAD)를 직접 구현한 CLI 프로그램입니다.
커밋 로그(위상 정렬), 최단 경로(BFS), 조상 탐색, 역색인 검색, 직접 구현한 병합 정렬을 담았습니다.

- Python 3.10 이상, 외부 라이브러리 없음 (표준 라이브러리만 사용)
- 그래프 라이브러리, `sorted()`, `list.sort()` 미사용
- 데이터는 메모리에만 저장 (종료하면 사라짐)

## 실행

```bash
python main.py                    # mini-git> 프롬프트에서 명령 입력, exit/quit로 종료
python main.py < examples/demo.txt  # 준비된 시나리오를 한 번에 실행
python -m unittest discover -s tests -v   # 테스트 37개
```

## 명령어

명령어는 대소문자를 구분하지 않습니다. 공백이 들어간 인자는 따옴표로 감쌉니다.

| 명령 | 동작 |
|---|---|
| `INIT <user_name>` | 저장소 초기화: `main` 브랜치 생성, HEAD=main, 현재 사용자 설정. 다시 실행하면 이력은 유지하고 사용자만 바꿈(`Reinitialized`) |
| `BRANCH <branch_name>` | 현재 HEAD 커밋을 가리키는 새 브랜치 생성 |
| `SWITCH <branch_name>` | HEAD를 해당 브랜치로 이동 |
| `COMMIT <message>` | HEAD 커밋을 부모로 하는 새 커밋 생성 + 역색인 갱신 |
| `LOG` | 부모가 항상 자식보다 먼저 나오는 순서(위상 정렬)로 출력 |
| `LOG --sort-by=date\|author` | 날짜 / 작성자 기준 병합 정렬 |
| `PATH <commit1> <commit2>` | 무방향 최단 경로(동률이면 사전순 최소), 없으면 `No path` |
| `ANCESTORS <commit_hash>` | 도달 가능한 모든 조상 (가까운 순) |
| `SEARCH <keyword>` | 메시지에 키워드가 있는 커밋 (역색인) |
| `SEARCH --author=<name>` | 해당 작성자의 커밋 (역색인) |
| `HELP`, `EXIT`, `QUIT` | 도움말 / 종료 |

커밋을 지정하는 자리에는 전체 hash, 4자 이상 고유 접두어, `HEAD`, 브랜치 이름을 쓸 수 있습니다.

에러 메시지: `Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>`,
`Branch already exists: <name>`, `Unknown command: <cmd>`, `Not a repository. Run INIT <user_name> first.`

## 실행 예시

```text
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice
mini-git> commit "Initial commit"
[main c4d65ad] Initial commit
mini-git> branch feature
Created branch: feature
mini-git> switch feature
Switched to branch: feature
mini-git> commit "Add login feature"
[feature 03272a3] Add login feature
mini-git> switch main
Switched to branch: main
mini-git> commit "Add payment feature"
[main 3e543d1] Add payment feature
mini-git> init "Bob Lee"
Reinitialized existing repository.
Current branch: main
Current user: Bob Lee
mini-git> commit "Fix login bug"
[main f074a4c] Fix login bug
mini-git> log
commit c4d65ad (Alice, 2026-11-28 02:00:29) [main]
    parent: (root)
    Initial commit
commit 03272a3 (Alice, 2026-11-28 02:00:29) [feature]  <- feature
    parent: c4d65ad
    Add login feature
commit 3e543d1 (Alice, 2026-11-28 02:00:29) [main]
    parent: c4d65ad
    Add payment feature
commit f074a4c (Bob Lee, 2026-11-28 02:00:29) [main]  <- HEAD -> main
    parent: 3e543d1
    Fix login bug
mini-git> path feature main
Path: 03272a3 -> c4d65ad -> 3e543d1 -> f074a4c (3 edges)
mini-git> ancestors HEAD
Ancestors of f074a4c (2):
- 3e543d1: Add payment feature (Alice)
- c4d65ad: Initial commit (Alice)
mini-git> search "LOGIN"
Found 2 commits:
- 03272a3: Add login feature (Alice)
- f074a4c: Fix login bug (Bob Lee)
mini-git> search --author="bob lee"
Found 1 commit:
- f074a4c: Fix login bug (Bob Lee)
mini-git> switch hotfix
Unknown branch: hotfix
mini-git> path abcdef0 main
Unknown commit: abcdef0
mini-git> commit Fix typo
Invalid args
mini-git> exit
Bye.
```

`LOG` 각 줄의 `[main]`은 커밋이 만들어진 브랜치, `<- HEAD -> main`은 지금 그 커밋을 가리키는 브랜치입니다.
`No path`는 커밋 전에 만든 브랜치에서 커밋해 루트가 두 개가 되면 확인할 수 있습니다:
`init a` → `branch orphan` → `commit "root1"` → `switch orphan` → `commit "root2"` → `path main orphan`.

## 프로젝트 구조

```text
main.py                  엔트리 포인트 (REPL 시작)
minigit/
  models.py              Commit 노드 (hash, message, author, timestamp, parents, seq, branch)
  repository.py          저장소 상태와 명령별 도메인 로직 (Repository)
  graph.py               그래프 탐색: BFS 순회 / BFS 거리 / 최단 경로 / 위상 정렬(Kahn)
  sorting.py             병합 정렬 직접 구현 (key 함수로 기준 교체)
  index.py               역색인 (keyword -> hashes, author -> hashes)
  cli.py                 명령 파싱(shlex) → 실행 → 출력, REPL 루프
tests/                   unittest 37개 (알고리즘 단위 + 명령 통합 + 제약 검사)
examples/demo.txt        시연 시나리오
```

계층은 `cli`(입출력) → `repository`(상태/규칙) → `graph`·`sorting`·`index`(순수 알고리즘)로 한 방향만 의존합니다.
알고리즘 모듈은 `Repository`를 모르기 때문에 단독으로 테스트할 수 있습니다.

## 설계 설명

### 저장소 / 브랜치 / HEAD / 사용자 분리

| 상태 | 자료구조 | 책임 |
|---|---|---|
| 커밋 저장소 | `commits: dict[hash, Commit]` | 커밋 노드 보관, hash로 평균 O(1) 조회 |
| 역방향 간선 | `children: dict[hash, list[hash]]` | 커밋은 부모만 알기 때문에, 자식 방향 이동(LOG·PATH)용 인접 리스트를 따로 둠 |
| 생성 순서 | `creation_order: list[hash]` | 결정적인 출력 순서, 정렬 동률 처리 기준 |
| 브랜치 | `branches: dict[name, hash \| None]` | 브랜치는 커밋을 가리키는 **포인터**일 뿐. 커밋하면 HEAD 브랜치의 값만 바뀜 |
| HEAD | `head: str` (브랜치 이름) | 지금 작업 중인 브랜치. `head_commit = branches[head]` |
| 사용자 | `user: str` | 새 커밋의 author |
| 검색 | `index: InvertedIndex` | 키워드/작성자 → 커밋 hash 목록 |

`Commit`은 `frozen=True` 데이터클래스라서 만든 뒤에는 바뀌지 않습니다(Git 객체가 불변인 것과 같음).

### 커밋 hash: 해시맵 + 유일성 보장

- `commits` 딕셔너리의 키가 hash이므로 `PATH`, `ANCESTORS`에서 커밋을 찾는 비용은 평균 O(1)입니다.
- hash = `SHA-1(생성순번 seq | 부모 | 작성자 | 메시지 | 시각 | salt)`의 앞 7자리.
  - `seq`(증가 카운터)가 들어가서 같은 메시지를 같은 시각에 반복 커밋해도 입력이 항상 다릅니다.
  - 7자리로 자르면 이론상 충돌할 수 있으므로, 만든 값이 이미 `commits`에 있으면 `salt`를 올려 다시 계산합니다.
    따라서 세션 안에서 중복이 없습니다 (테스트: 같은 메시지 2000번 커밋 → 2000개 모두 다름).

### 역색인 갱신 시점

`Repository.commit()` → `_store()`에서 커밋을 해시맵에 넣는 바로 그 자리에서 `index.add()`를 호출합니다.
커밋 생성과 색인 갱신이 한 함수 안에서 같이 일어나므로, 색인에 빠진 커밋이 생길 수 없습니다.

- 키워드: 메시지를 공백으로 `split` → `lower()` → 앞뒤 문장부호 제거 → 같은 커밋 안 중복 제거 → `keyword -> [hash]`에 append
- 작성자: 이름을 소문자로 정규화 → `author -> [hash]`에 append
- posting 리스트는 커밋 생성 순서대로 쌓이므로 검색 결과가 별도 정렬 없이 시간순입니다.
- 여러 단어 검색(`SEARCH "login bug"`)은 각 단어 posting의 교집합(AND)입니다.

### 그래프 탐색 재사용

`graph.py`의 모든 함수는 "노드 → 이웃 목록" 함수(`neighbors`)를 인자로 받습니다. 간선을 어떻게 볼지는 호출하는 쪽이 정합니다.

| 명령 | 사용하는 함수 | 넘기는 이웃 함수 |
|---|---|---|
| `LOG` | `topological_order` (Kahn) | `parents_of`, `children_of` |
| `PATH` | `shortest_path` → 내부에서 `bfs_distances` | `undirected_neighbors` (부모 + 자식) |
| `ANCESTORS` | `bfs_order` | `parents_of` |

탐색 코드는 하나이고 간선 정의만 바꿔 끼우는 구조라서, 새 탐색 명령을 추가해도 이웃 함수만 만들면 됩니다.

### docstring / 주석 기준

- 모든 모듈, 클래스, 공개 함수에 docstring: **무엇을 돌려주는지**와 **왜 이 방식인지**(복잡도, 동률 규칙, 정확성 근거)를 씁니다.
- 코드만 봐도 알 수 있는 내용은 주석으로 반복하지 않습니다.
- 정렬·탐색처럼 평가 기준이 있는 로직에는 시간복잡도와 안정성/정확성 근거를 docstring에 적었습니다.

## 알고리즘과 개념

### 커밋 그래프가 DAG인 이유

- 커밋은 만들 때 **이미 있는** 커밋만 부모로 가리키고, 만든 뒤에는 바뀌지 않습니다. 그래서 간선은 항상 "새 커밋 → 옛 커밋" 방향이고 되돌아오는 간선이 생길 수 없습니다.
- merge 커밋은 부모가 2개 이상이라서 트리가 아니라 그래프입니다 → 방향 있는 비순환 그래프(DAG).
- 사이클이 생기면: 조상 탐색이 끝나지 않거나(무한 루프), "부모가 먼저"인 순서가 존재하지 않아 로그를 만들 수 없고, 어느 커밋이 먼저인지(이력의 시간 순서) 자체가 모순됩니다.
  Git에서 hash가 부모 hash를 포함하는 구조이므로, 사이클을 만들려면 아직 없는 커밋의 hash를 미리 알아야 해서 사실상 불가능합니다.
- 구현에서는 `topological_order`가 출력 개수 < 노드 수이면 사이클로 판단해 `ValueError`를 냅니다 (테스트 있음).

### LOG: 부모가 먼저 — 위상 정렬 (Kahn 알고리즘)

1. 각 커밋의 진입 차수 = 부모 수
2. 진입 차수 0(루트)인 커밋을 큐에 넣음
3. 큐에서 꺼내 출력하고, 그 자식들의 진입 차수를 1씩 줄임. 0이 된 자식을 큐에 넣음
4. 모두 출력될 때까지 반복 — O(V + E)

자식은 부모가 **전부** 출력된 뒤에야 큐에 들어가므로 merge 커밋(부모 2개)도 두 부모 뒤에 나옵니다.
시작 노드 목록을 생성 순서로 넣어서, 조건이 같은 커밋끼리는 만든 순서가 유지됩니다.

### PATH: BFS + 무방향 간선 + 사전순 최소

- 간선에 가중치가 없으므로 "간선 수 최소" 경로는 BFS로 구합니다. O(V + E)
- **무방향인 이유**: 부모 방향만 보면 `feature`와 `main`처럼 갈라진 브랜치의 커밋끼리는 서로 도달할 수 없습니다. 무방향으로 보면 "공통 조상을 거쳐 얼마나 떨어져 있나"라는 두 커밋 사이 거리를 잴 수 있습니다.
- **사전순 최소 경로**:
  1. `target`에서 BFS를 돌려 모든 노드의 `target`까지 거리를 구합니다.
  2. `source`부터 한 걸음씩, 거리가 정확히 1 줄어드는 이웃 중 가장 작은 hash를 고릅니다.
  3. hash 길이가 모두 7자로 같아서 `"h1->h2->..."` 문자열 비교 = 앞 노드부터 hash 비교이므로, 매 단계 최소를 고르는 그리디가 정답입니다.
- `target`이 BFS에서 도달되지 않으면 `No path`.

### ANCESTORS: 부모 방향 BFS

`parents_of`만 따라 BFS. `visited` 집합으로 각 커밋을 한 번만 방문하므로, merge로 같은 조상에 여러 길로 닿아도 빠짐없이·중복 없이 나옵니다. O(V + E)

### 정렬: 병합 정렬 (`sorting.merge_sort`)

| 항목 | 값 |
|---|---|
| 평균 시간복잡도 | O(n log n) |
| 최악 시간복잡도 | O(n log n) — 입력 상태와 상관없이 항상 반으로 나눔 (퀵 정렬의 최악 O(n²) 같은 경우가 없음) |
| 공간 | O(n) 보조 리스트 |
| 안정 정렬 | **예** — 병합할 때 키가 같으면(`<=`) 왼쪽 원소를 먼저 넣음 |

- 비교 기준은 `key` 함수로 주입합니다. `date`는 `(timestamp, seq)`, `author`는 `author.lower()`.
- `author` 정렬은 입력을 이미 시간순으로 넣고 안정 정렬을 쓰기 때문에, 같은 작성자 안에서는 시간순이 유지됩니다.

### 역색인이 순회 검색보다 빠른 이유

| 방식 | 검색 비용 |
|---|---|
| 순회 검색 | 모든 커밋 N개의 메시지를 열어 단어 비교 → O(N × 메시지 길이) |
| 역색인 | 해시맵에서 단어 키 조회 O(1) + 결과 k개 출력 O(k) |

색인을 만드는 비용(커밋마다 토큰 수만큼 append)을 **쓰기 시점에 미리** 내고, 읽기(검색)를 결과 크기에만 비례하게 만든 것입니다.
검색이 커밋보다 훨씬 자주 일어날수록 이득이 커집니다.

## 응용·확장 고찰

### 커밋 수가 10배가 되면

| 지점 | 현재 | 병목 이유 / 개선 |
|---|---|---|
| hash 접두어 조회 `resolve` | O(N) 선형 스캔 | 트라이(prefix tree) 또는 정렬된 hash 배열 + 이분 탐색 → O(접두어 길이) / O(log N) |
| `LOG --sort-by` | 호출마다 O(N log N) 재정렬 | date는 생성 순서가 곧 시간순이므로 정렬 불필요. author는 작성자별 버킷(이미 author 색인)을 이름순으로 이어 붙이기 |
| `PATH` | 쿼리마다 O(V + E) BFS | 양쪽에서 동시에 넓혀가는 양방향 BFS로 탐색 범위 축소. 반복 질의가 많으면 루트로부터의 세대 번호(generation number)로 가지치기 |
| `ANCESTORS` | O(조상 수) | 결과 크기 자체가 하한. 출력이 문제라면 페이지 단위 출력 |
| 다중 키워드 검색 | 첫 posting 기준 교집합 | 가장 짧은 posting부터 교집합(빠르게 줄어듦) |
| 병합 정렬 재귀 | 깊이 log N | 10배 늘어도 깊이 +3~4 정도라 문제 없음 |

### PATH를 "부모 방향만 허용"으로 바꾸면

- **결과**: 경로는 "자손 → 조상" 방향으로만 존재합니다. `feature`와 `main`처럼 갈라진 커밋 사이, 조상 → 자손 방향 질의는 모두 `No path`가 됩니다.
  merge가 없는 이력에서는 경로가 첫 부모 사슬 하나뿐이라 "최단"의 의미가 거의 사라지고, merge가 있을 때만 여러 경로 중 최단을 고르는 의미가 생깁니다.
- **구현 변경**: `shortest_path`가 받는 이웃 함수를 `undirected_neighbors` → `parents_of`로 바꿉니다.
  단, 현재 구현은 `target`에서 거꾸로 BFS해 "target까지 거리"를 구하므로, 방향 그래프에서는 그 BFS에 **역방향 간선(`children_of`)** 을 써야 합니다.
  즉 `shortest_path(source, target, forward=parents_of, backward=children_of)`처럼 이웃 함수를 두 개 받도록 바꾸면 됩니다. 나머지 그리디 로직은 그대로입니다.

### `LOG --sort-by=author`가 "부모-자식 선후도 유지"로 강화되면

두 조건이 충돌할 수 있으므로(부모가 Bob, 자식이 Alice) 정렬이 아니라 **우선순위가 있는 위상 정렬**로 풉니다.
Kahn 알고리즘에서 FIFO 큐 대신 "지금 출력 가능한(부모가 모두 출력된) 커밋들" 중 `(author, timestamp)`가 가장 작은 것을 꺼냅니다.
가능한 범위에서 작성자순이 되고, 부모-자식 순서는 절대 깨지지 않습니다.
후보 집합은 직접 구현한 최소 힙으로 관리하면 O((V + E) log V), 선형 탐색으로 고르면 O(V²)입니다.

### hash 생성: 카운터 기반 ↔ 난수 기반

| | 카운터 기반 (`c1`, `c2` …) | 난수 기반 |
|---|---|---|
| 유일성 | 증가만 하므로 구조적으로 보장 | 충돌 검사 필요 (7자리 16진수 = 2²⁸, 생일 문제로 약 2만 개쯤이면 충돌 확률 50%) |
| 테스트 | 기대값을 코드에 그대로 적을 수 있음 | 실행마다 달라서 출력에서 hash를 파싱하거나 seed를 고정해야 함 |
| 재현성 | 같은 입력 → 같은 hash | seed를 주입하지 않으면 재현 불가 |
| 디버깅 | hash만 보고 생성 순서를 알 수 있음 | 순서 정보가 없음. 대신 의미 없는 값이라 순서를 가정한 버그를 막음 |
| 분산 환경 | 여러 저장소가 같은 번호를 만들어 충돌 | 독립적으로 만들어도 충돌 확률 낮음 |

이 구현은 그 중간입니다: `seq`(카운터)를 넣은 SHA-1이라 유일성은 카운터처럼 강하고 겉보기는 Git과 비슷합니다.
시각이 입력에 들어가서 실행마다 값이 달라지므로, 테스트에서는 `Repository(clock=FakeClock())`로 시계를 주입해 timestamp를 고정하고 hash는 출력에서 파싱해 씁니다.

## 요구사항 체크

- [x] `INIT` / `BRANCH` / `SWITCH` / `COMMIT` (커밋 hash 출력)
- [x] `LOG` 부모 우선(위상 정렬), `LOG --sort-by=date|author`
- [x] `PATH` 무방향 최단 경로 + 사전순 최소, 없으면 `No path`
- [x] `ANCESTORS` 모든 조상
- [x] `SEARCH <keyword>` / `SEARCH --author=<name>` 역색인 기반
- [x] REPL (`mini-git>`), `exit`/`quit` 종료, 대소문자 무시, 따옴표 인자
- [x] 표준 에러 메시지 `Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>`
- [x] `sorted()` / `list.sort()` 미사용 (테스트에서 AST로 검사), 그래프 라이브러리 미사용
- [x] 알고리즘(탐색/정렬/색인) 별도 모듈 분리, docstring 작성

# 명세: URL 단축기

## 1. 무엇을 만드는가

사용자가 긴 웹 주소(`http://` 또는 `https://`)를 입력하면 짧은 base62 단축 코드를 발급하고, 단축 주소로 접속하면 원래 URL로 리다이렉트(`302 Found`)하는 URL 단축기 웹 애플리케이션을 만든다.
또한 `/table` 화면에서 직접 구현한 해시 테이블(개별 체이닝 및 선형 탐지)의 내부 버킷 상태와 호너(Horner) 해시 계산 근거를 실시간으로 확인할 수 있게 한다.

## 2. base62 인코딩 (`src/base62.py`)

- 문자표(62진법 순서): `"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"` (`0`→0, `9`→9, `a`→10, `z`→35, `A`→36, `Z`→61).
- `encode(n: int) -> str`
  - `n == 0`이면 `"0"`을 반환한다.
  - `n < 0`이거나 `int`가 아닌 값(및 `bool`)이면 `ValueError`를 발생시킨다.
- `decode(s: str) -> int`
  - 빈 문자열이거나 문자표에 없는 글자가 포함되면 `ValueError`를 발생시킨다.
  - 모든 음이 아닌 정수 `n`에 대해 `decode(encode(n)) == n`을 만족해야 한다.

## 3. 해시 테이블 (`src/hash_table.py`, `src/linear_probing.py`)

- **금지 사항**: `src/` 아래 모든 모듈에서 파이썬 내장 `dict`, `set`, 내장 `hash()`를 사용하지 않는다. 외부 라이브러리도 사용하지 않고 Python 표준 모듈만 사용한다.
- **공통 해시 함수(호너의 방법)**:
  - 문자열 키 `k`에 대해 초기값 `h = 0`에서 시작해 각 문자 `ch`마다 `h = (31 * h + ord(ch)) % M`을 계산한다.
  - `horner_hash(key, table_size)`와 단계별 계산 근거를 반환하는 `explain_horner_hash(key, table_size)` 함수를 제공한다.
- **개별 체이닝 (`HashTable`, `src/hash_table.py`)**:
  - 각 버킷은 단일 연결 리스트(`_Node(key, value, next)`)의 헤드 포인터를 저장한다.
  - 초기 크기 `M = 16`(생성자 인자로 변경 가능).
  - `auto_resize=True`일 때 적재율 `α = N / M > 0.75`이면 테이블 크기를 `2 * M`으로 늘리고 모든 항목을 재해싱한다.
- **선형 탐지 (`LinearProbingHashTable`, `src/linear_probing.py`)**:
  - `HashTable`과 동일한 공개 인터페이스를 제공한다: `put(key, value)`, `get(key, default=None)`, `get_with_probes(key)`, `contains(key)`, `delete(key)`, `keys()`, `items()`, `__len__()`, `load_factor()`, `inspect_state()`.
  - 충돌 시 `(idx + 1) % M`으로 순환(wrap-around)하며 빈 칸을 찾는다.
  - 삭제 시 단순 `None`으로 비우지 않고 전용 삭제 표시자(`_DELETED` tombstone)를 기록해 뒤쪽 클러스터 탐색이 끊기지 않도록 한다.
  - `auto_resize=True`일 때 적재율 `α > 0.5`이면 크기를 `2 * M`으로 늘리고 tombstone을 제거하며 재해싱한다.
  - `auto_resize=False`인 고정 크기 테이블이 가득 찬 상태에서 새 키를 삽입하면 `OverflowError`를 발생시킨다.

## 4. 단축기 (`src/shortener.py`)

- `UrlShortener(table_factory=HashTable, initial_capacity=16)` 형태로 해시 테이블 구현체를 주입받아 개별 체이닝과 선형 탐지 모두에서 동일하게 동작한다.
- `shorten(url: str) -> str`
  - 앞뒤 공백을 제거한 뒤 `http://` 또는 `https://`로 시작하고 호스트명이 존재하는 유효 URL만 허용한다. 잘못된 URL은 `ValueError`를 발생시킨다.
  - **중복 URL 처리**: 이미 등록된 URL을 다시 넣으면 새 코드를 발급하지 않고 기존 단축 코드를 반환한다(내부적으로 역방향 조회용 해시 테이블 `url_to_code`를 직접 구현한 해시 테이블로 유지).
  - 신규 URL은 1부터 증가하는 정수 ID를 `base62.encode`로 변환해 코드로 사용한다.
- `expand(code: str) -> str | None`
  - 등록된 코드면 원래 URL을 반환하고, 존재하지 않거나 비어 있으면 `None`을 반환한다.

## 5. 웹 서버 (`src/server.py`)

- Python 표준 `http.server.HTTPServer`로 동작하며 `--port` 인자(기본값 `8000`)를 받는다.
- 프록시 환경(GitHub Codespaces 등)에서 `X-Forwarded-Proto`, `X-Forwarded-Host` 헤더를 우선 읽어 브라우저에서 바로 클릭할 수 있는 단축 URL을 생성한다.
- 엔드포인트:
  - `GET /`: URL 입력 폼, 최근 단축 결과, 등록된 URL 목록, `/table` 링크.
  - `POST /shorten`: 폼(`url=...`)을 받아 단축 코드를 발급하고 결과를 표시한다. 잘못된 URL은 HTTP `400`과 오류 안내를 반환한다.
  - `GET /table`: 현재 해시 테이블(`?mode=chaining` 또는 `?mode=linear`)의 크기 `M`, 항목 수 `N`, 적재율 `α`, 버킷별 연결 리스트/배열 슬롯 상태, 각 키의 호너 해시 단계별 계산 근거를 시각화한다.
  - `GET /<code>`: 등록된 단축 코드면 `302 Found` (`Location: <원본 URL>`), 없으면 `404 Not Found`.

## 6. 경계 사례 (테스트로 검증할 항목)

1. `base62.encode(0) == "0"`, `decode("0") == 0`, 큰 정수(64비트 이상) 왕복 일치.
2. `base62.encode(-1)`, `encode(True)`, `encode("1")`, `decode("")`, `decode("a-b")`, `decode("한글")` → 모두 `ValueError`.
3. 해시 충돌 유도(작은 `M=4`, `auto_resize=False`)에서 체이닝 연결 리스트 삽입·갱신·조회·삭제 정확성.
4. 선형 탐지 끝 칸(`M - 1`)에서 충돌 시 `0`번 칸으로 순환(wrap-around) 배치 및 조회.
5. 선형 탐지 클러스터 중간 키 삭제 후 뒤쪽 키 조회 성공(tombstone 처리) 및 tombstone 슬롯 재사용.
6. 고정 크기(`auto_resize=False`) 선형 탐지 테이블이 가득 찼을 때 새 키 삽입 시 `OverflowError`, 기존 키 갱신은 성공.
7. 체이닝은 `α > 0.75`, 선형 탐지는 `α > 0.5`일 때 크기를 2배로 늘리는데, 늘린 뒤에도 넣어 둔 키와 값이 하나도 빠지지 않아야 한다.
8. `UrlShortener`에 `HashTable`과 `LinearProbingHashTable` 중 어느 쪽을 넣어도 결과가 같아야 한다. 같은 URL을 두 번 넣으면 같은 코드가 나오고, 등록되지 않은 코드는 `None`을 돌려주고, 잘못된 URL(`""`, `"ftp://..."`, `"not-a-url"`)은 `ValueError`가 난다.
9. 정적 AST 검사로 `src/*.py` 전체에 `dict`, `set`, `hash()` 사용이 0건임을 자동 검증.

# 구현 계획 (PLAN.md)

## 단계별 작업 순서

1. **규칙 및 명세 확정**
   - `SPEC.md`의 템플릿 주석을 제거하고 경계 사례(0, 음수, 잘못된 문자, 충돌, wrap-around, 가득 찬 테이블, 삭제 tombstone, 잘못된 URL)를 구체화한다.
   - `.github/copilot-instructions.md`에 표준 모듈 전용 및 `src/` 내 `dict`/`set`/`hash()` 금지 규칙을 명시한다.

2. **base62 인코딩 (`src/base62.py` + `tests/test_base62.py`)**
   - `0-9`, `a-z`, `A-Z` 순서의 `encode`, `decode` 구현 및 경계값 검증 테스트 통과.

3. **개별 체이닝 해시 테이블 (`src/hash_table.py` + `tests/test_hash_table.py`)**
   - 호너의 방법 해시 함수(`31*h + ord(c) mod M`)와 계산 근거 함수(`explain_horner_hash`) 작성.
   - 단일 연결 리스트 기반 `HashTable` 구현(`put`, `get`, `get_with_probes`, `contains`, `delete`, 자동 리사이징 `α > 0.75`).

4. **URL 단축기 및 웹 서버 (`src/shortener.py`, `src/server.py` + `tests/test_shortener.py`)**
   - 두 개의 해시 테이블(`code_to_url`, `url_to_code`)로 중복 URL 방지 및 양방향 조회 구현.
   - 표준 `http.server` 기반 웹 UI(`/`, `/shorten`, `/<code>`, `/table`) 구현 및 `X-Forwarded-Host`/`X-Forwarded-Proto` 프록시 대응.

5. **선형 탐지 해시 테이블 (`src/linear_probing.py` + `tests/test_linear_probing.py`)**
   - `HashTable`과 완전히 동일한 인터페이스로 개방 주소법 선형 탐지 구현.
   - 끝 칸 wrap-around, `_DELETED` tombstone 삭제 처리, 가득 찬 테이블 `OverflowError`, `α > 0.5` 리사이징 검증.
   - `UrlShortener`에 `LinearProbingHashTable`을 주입해 동일한 단축기 테스트 스위트 통과 및 `/table` 화면 전환 지원.

6. **정적 규칙 검사 (`tests/test_rules.py`)**
   - `ast` 모듈로 `src/*.py` 전체에 `dict`, `set`, `hash()` 호출이나 딕셔너리/집합 리터럴이 없는지 자동 검증.

7. **적재율별 탐지 횟수 실험 (`experiments/probe_experiment.py`)**
   - 고정 테이블 크기 `M = 1009`, 적재율 `α = 0.1 ~ 0.9`에서 같은 키 집합으로 체이닝 vs 선형 탐지의 성공/실패 탐색 평균 비교 횟수를 20회 반복 측정.
   - 이론값(`1+α/2`, `α`, `(1+1/(1-α))/2`, `(1+1/(1-α)²)/2`)과 함께 `experiments/results.csv` 및 비교 그래프 `experiments/comparison.svg` 생성.

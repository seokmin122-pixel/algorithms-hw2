# Copilot / Agent 작업 규칙

1. **외부 라이브러리 금지**: Python 표준 라이브러리만 사용한다(`http.server`, `urllib.parse`, `unittest`, `csv`, `random`, `math`, `html`, `ast` 등).
2. **`src/` 내장 해시 자료구조 금지**: `src/` 디렉터리 아래의 모든 파일에서 `dict`, `set`, 딕셔너리/집합 리터럴(`{...}`), 내장 `hash()` 함수를 절대 사용하지 않는다.
3. **명세 우선**: 새로운 기능을 구현하거나 수정하기 전에 `SPEC.md`와 `PLAN.md`를 먼저 확인하고, 모든 해시 테이블 구현체(`HashTable`, `LinearProbingHashTable`)는 동일한 공개 인터페이스를 유지한다.
4. **호너 해시 통일**: 모든 해시 테이블은 `h = (31 * h + ord(ch)) % M` 공식을 공유하며, `/table`에서 문자별 계산 근거를 확인할 수 있게 유지한다.
5. **프록시 호환**: `src/server.py`는 단축 URL 표시 시 `X-Forwarded-Proto`와 `X-Forwarded-Host` 헤더를 우선 사용한다.
6. **변경 후 검증 필수**: 코드를 수정한 뒤에는 반드시 `make test`(또는 `python3 -m unittest discover -s tests -v`)를 실행해 전체 테스트 통과를 확인한다.

"""URL 단축기 핵심 로직.

개별 체이닝(HashTable)과 선형 탐지(LinearProbingHashTable)를
동일한 인터페이스로 교체하여 사용할 수 있다.
dict/set/내장 hash()를 사용하지 않는다.
"""

from urllib.parse import urlparse

from src import base62
from src.hash_table import HashTable


def validate_url(url: str) -> str:
    """URL 유효성을 검사하고 앞뒤 공백을 정리한 문자열을 반환한다."""
    if not isinstance(url, str):
        raise ValueError("URL은 문자열이어야 합니다.")
    cleaned = url.strip()
    if not cleaned:
        raise ValueError("URL이 비어 있습니다.")
    if any(ch.isspace() for ch in cleaned):
        raise ValueError("URL 내부에 공백 문자를 포함할 수 없습니다.")

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("URL은 http:// 또는 https://로 시작해야 합니다.")
    if not parsed.netloc:
        raise ValueError("URL에 호스트(도메인) 주소가 필요합니다.")
    return cleaned


class UrlShortener:
    """해시 테이블 구현체를 주입받아 동작하는 URL 단축기."""

    def __init__(self, table_factory=HashTable, initial_capacity: int = 16):
        self._table_factory = table_factory
        self._code_to_url = table_factory(capacity=initial_capacity)
        self._url_to_code = table_factory(capacity=initial_capacity)
        self._next_id = 1
        self._history = []

    @property
    def code_table(self):
        return self._code_to_url

    @property
    def url_table(self):
        return self._url_to_code

    def __len__(self) -> int:
        return len(self._code_to_url)

    def shorten(self, url: str) -> str:
        """유효한 URL을 base62 코드로 단축한다. 이미 등록된 URL은 기존 코드를 반환한다."""
        cleaned = validate_url(url)
        existing_code = self._url_to_code.get(cleaned)
        if existing_code is not None:
            return existing_code

        code = base62.encode(self._next_id)
        self._next_id += 1
        self._code_to_url.put(code, cleaned)
        self._url_to_code.put(cleaned, code)
        self._history.append((code, cleaned))
        return code

    def expand(self, code: str):
        """단축 코드에 해당하는 원본 URL을 반환한다. 없으면 None."""
        if not isinstance(code, str) or len(code) == 0:
            return None
        return self._code_to_url.get(code)

    def recent_entries(self) -> list:
        """등록된 (code, url) 목록을 최신순으로 반환한다."""
        out = []
        for idx in range(len(self._history) - 1, -1, -1):
            out.append(self._history[idx])
        return out

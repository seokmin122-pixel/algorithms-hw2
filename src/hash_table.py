"""개별 체이닝(Separate Chaining) 기반 해시 테이블과 호너(Horner) 해시 함수.

Python 표준 모듈만 사용하며 dict/set/내장 hash()를 사용하지 않는다.
"""

HORNER_BASE = 31


def horner_hash(key: str, table_size: int) -> int:
    """호너의 방법으로 문자열 키의 버킷 인덱스를 계산한다: h = (31*h + ord(c)) % M."""
    if not isinstance(key, str):
        raise TypeError(f"키는 문자열이어야 합니다: {type(key).__name__}")
    if table_size <= 0:
        raise ValueError("테이블 크기는 1 이상이어야 합니다.")
    h = 0
    for ch in key:
        h = (HORNER_BASE * h + ord(ch)) % table_size
    return h


def explain_horner_hash(key: str, table_size: int) -> list:
    """호너 해시 계산 과정을 문자별 튜플 목록으로 반환한다.

    각 원소: (문자, ord(문자), 이전 h, 계산 후 h)
    """
    if not isinstance(key, str):
        raise TypeError(f"키는 문자열이어야 합니다: {type(key).__name__}")
    if table_size <= 0:
        raise ValueError("테이블 크기는 1 이상이어야 합니다.")
    steps = []
    h = 0
    for ch in key:
        prev_h = h
        code = ord(ch)
        h = (HORNER_BASE * prev_h + code) % table_size
        steps.append((ch, code, prev_h, h))
    return steps


class _Node:
    """체이닝 버킷용 단일 연결 리스트 노드."""

    __slots__ = ("key", "value", "next")

    def __init__(self, key: str, value, next_node=None):
        self.key = key
        self.value = value
        self.next = next_node


class HashTable:
    """개별 체이닝(Separate Chaining) 해시 테이블."""

    def __init__(
        self,
        capacity: int = 16,
        max_load_factor: float = 0.75,
        auto_resize: bool = True,
    ):
        if capacity <= 0:
            raise ValueError("초기 테이블 크기는 1 이상이어야 합니다.")
        self._capacity = capacity
        self._max_load_factor = max_load_factor
        self._auto_resize = auto_resize
        self._buckets = [None] * capacity
        self._size = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def __len__(self) -> int:
        return self._size

    def load_factor(self) -> float:
        return self._size / self._capacity

    def _hash(self, key: str) -> int:
        return horner_hash(key, self._capacity)

    def _resize(self, new_capacity: int) -> None:
        old_buckets = self._buckets
        self._capacity = new_capacity
        self._buckets = [None] * new_capacity
        for head in old_buckets:
            node = head
            while node is not None:
                nxt = node.next
                idx = self._hash(node.key)
                node.next = self._buckets[idx]
                self._buckets[idx] = node
                node = nxt

    def put(self, key: str, value) -> int:
        """키-값을 저장(또는 갱신)하고, 키 비교 횟수를 반환한다."""
        idx = self._hash(key)
        node = self._buckets[idx]
        probes = 0
        while node is not None:
            probes += 1
            if node.key == key:
                node.value = value
                return probes
            node = node.next

        self._buckets[idx] = _Node(key, value, self._buckets[idx])
        self._size += 1
        if self._auto_resize and self.load_factor() > self._max_load_factor:
            self._resize(self._capacity * 2)
        return probes

    def get_with_probes(self, key: str, default=None) -> tuple:
        """(found: bool, value, probes: int)를 반환한다.

        probes는 연결 리스트에서 키를 비교한 횟수다.
        성공 탐색 기댓값 ≈ 1 + α/2, 실패 탐색 기댓값 ≈ α.
        """
        idx = self._hash(key)
        node = self._buckets[idx]
        probes = 0
        while node is not None:
            probes += 1
            if node.key == key:
                return (True, node.value, probes)
            node = node.next
        return (False, default, probes)

    def get(self, key: str, default=None):
        found, value, _ = self.get_with_probes(key, default)
        return value if found else default

    def find(self, key: str, default=None) -> tuple:
        """(found: bool, value, probes: int)를 반환한다 (과제 인터페이스 호환)."""
        return self.get_with_probes(key, default)

    def contains(self, key: str) -> bool:
        found, _, _ = self.get_with_probes(key)
        return found

    def __contains__(self, key: str) -> bool:
        return self.contains(key)

    def delete(self, key: str) -> bool:
        """키를 삭제하면 True, 없으면 False를 반환한다."""
        idx = self._hash(key)
        prev = None
        node = self._buckets[idx]
        while node is not None:
            if node.key == key:
                if prev is None:
                    self._buckets[idx] = node.next
                else:
                    prev.next = node.next
                self._size -= 1
                return True
            prev = node
            node = node.next
        return False

    def keys(self) -> list:
        out = []
        for head in self._buckets:
            node = head
            while node is not None:
                out.append(node.key)
                node = node.next
        return out

    def items(self) -> list:
        out = []
        for head in self._buckets:
            node = head
            while node is not None:
                out.append((node.key, node.value))
                node = node.next
        return out

    def inspect_state(self) -> list:
        """시각화(/table)용 버킷 목록 반환: [(bucket_idx, [(key, value), ...]), ...]."""
        rows = []
        for idx in range(self._capacity):
            chain = []
            node = self._buckets[idx]
            while node is not None:
                chain.append((node.key, node.value))
                node = node.next
            rows.append((idx, chain))
        return rows

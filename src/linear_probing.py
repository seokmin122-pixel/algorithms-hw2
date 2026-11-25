"""선형 탐지(Linear Probing, Open Addressing) 기반 해시 테이블.

HashTable(개별 체이닝)과 동일한 공개 인터페이스를 제공하며,
dict/set/내장 hash()를 사용하지 않는다.
"""

from src.hash_table import horner_hash


class _DeletedSentinel:
    """삭제된 칸(tombstone) 표시용 객체."""

    def __repr__(self) -> str:
        return "<DELETED>"


_DELETED = _DeletedSentinel()


class LinearProbingHashTable:
    """개방 주소법 선형 탐지(Linear Probing) 해시 테이블."""

    def __init__(
        self,
        capacity: int = 16,
        max_load_factor: float = 0.5,
        auto_resize: bool = True,
    ):
        if capacity <= 0:
            raise ValueError("초기 테이블 크기는 1 이상이어야 합니다.")
        self._capacity = capacity
        self._max_load_factor = max_load_factor
        self._auto_resize = auto_resize
        self._keys = [None] * capacity
        self._values = [None] * capacity
        self._size = 0
        self._tombstones = 0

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
        old_keys = self._keys
        old_values = self._values
        self._capacity = new_capacity
        self._keys = [None] * new_capacity
        self._values = [None] * new_capacity
        self._size = 0
        self._tombstones = 0
        for i in range(len(old_keys)):
            k = old_keys[i]
            if k is not None and k is not _DELETED:
                self._insert_no_resize(k, old_values[i])

    def _insert_no_resize(self, key: str, value) -> int:
        start = self._hash(key)
        first_deleted = -1
        probes = 0
        for step in range(self._capacity):
            idx = (start + step) % self._capacity
            probes += 1
            slot_key = self._keys[idx]
            if slot_key is None:
                target = first_deleted if first_deleted != -1 else idx
                if first_deleted != -1:
                    self._tombstones -= 1
                self._keys[target] = key
                self._values[target] = value
                self._size += 1
                return probes
            if slot_key is _DELETED:
                if first_deleted == -1:
                    first_deleted = idx
                continue
            if slot_key == key:
                self._values[idx] = value
                return probes

        if first_deleted != -1:
            self._tombstones -= 1
            self._keys[first_deleted] = key
            self._values[first_deleted] = value
            self._size += 1
            return probes

        raise OverflowError("해시 테이블이 가득 차서 더 이상 삽입할 수 없습니다.")

    def put(self, key: str, value) -> int:
        """키-값을 저장(또는 갱신)하고 탐지한 칸 수를 반환한다."""
        if self._auto_resize and (self._size + self._tombstones + 1) / self._capacity > self._max_load_factor:
            self._resize(self._capacity * 2)
        probes = self._insert_no_resize(key, value)
        if self._auto_resize and self.load_factor() > self._max_load_factor:
            self._resize(self._capacity * 2)
        return probes

    def get_with_probes(self, key: str, default=None) -> tuple:
        """(found: bool, value, probes: int)를 반환한다.

        probes는 배열에서 검사한 슬롯 수(빈 칸 포함)다.
        이론 기댓값(Knuth): 성공 (1 + 1/(1-α))/2, 실패 (1 + 1/(1-α)²)/2.
        """
        start = self._hash(key)
        probes = 0
        for step in range(self._capacity):
            idx = (start + step) % self._capacity
            probes += 1
            slot_key = self._keys[idx]
            if slot_key is None:
                return (False, default, probes)
            if slot_key is _DELETED:
                continue
            if slot_key == key:
                return (True, self._values[idx], probes)
        return (False, default, probes)

    def get(self, key: str, default=None):
        found, value, _ = self.get_with_probes(key, default)
        return value if found else default

    def find(self, key: str, default=None) -> tuple:
        """(found: bool, value, probes: int)를 반환한다 (HashTable 인터페이스 호환)."""
        return self.get_with_probes(key, default)

    def contains(self, key: str) -> bool:
        found, _, _ = self.get_with_probes(key)
        return found

    def __contains__(self, key: str) -> bool:
        return self.contains(key)

    def delete(self, key: str) -> bool:
        """키를 삭제(tombstone 표시)하면 True, 없으면 False를 반환한다."""
        start = self._hash(key)
        for step in range(self._capacity):
            idx = (start + step) % self._capacity
            slot_key = self._keys[idx]
            if slot_key is None:
                return False
            if slot_key is _DELETED:
                continue
            if slot_key == key:
                self._keys[idx] = _DELETED
                self._values[idx] = None
                self._size -= 1
                self._tombstones += 1
                return True
        return False

    def keys(self) -> list:
        out = []
        for k in self._keys:
            if k is not None and k is not _DELETED:
                out.append(k)
        return out

    def items(self) -> list:
        out = []
        for i in range(self._capacity):
            k = self._keys[i]
            if k is not None and k is not _DELETED:
                out.append((k, self._values[i]))
        return out

    def inspect_state(self) -> list:
        """시각화(/table)용 슬롯 목록 반환.

        각 원소: (slot_idx, status, key, value, home_idx, probe_distance)
        status: 'EMPTY' | 'DELETED' | 'OCCUPIED'
        """
        rows = []
        for idx in range(self._capacity):
            k = self._keys[idx]
            if k is None:
                rows.append((idx, "EMPTY", None, None, None, 0))
            elif k is _DELETED:
                rows.append((idx, "DELETED", None, None, None, 0))
            else:
                home = self._hash(k)
                dist = (idx - home) % self._capacity
                rows.append((idx, "OCCUPIED", k, self._values[idx], home, dist))
        return rows

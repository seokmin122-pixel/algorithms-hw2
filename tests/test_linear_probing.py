import unittest

from src.hash_table import horner_hash
from src.linear_probing import LinearProbingHashTable


def _find_keys_with_hash(target_bucket: int, capacity: int, count: int) -> list:
    found = []
    i = 0
    while len(found) < count:
        candidate = f"k{i}"
        if horner_hash(candidate, capacity) == target_bucket:
            found.append(candidate)
        i += 1
    return found


class TestLinearProbingHashTable(unittest.TestCase):
    def test_wrap_around_at_last_slot(self):
        # 끝 칸(M-1 = 4)으로 해시되는 키 3개를 삽입해 4 -> 0 -> 1 wrap-around 검증
        cap = 5
        ht = LinearProbingHashTable(capacity=cap, auto_resize=False)
        k1, k2, k3 = _find_keys_with_hash(cap - 1, cap, 3)

        ht.put(k1, "first")
        ht.put(k2, "second")
        ht.put(k3, "third")

        state = ht.inspect_state()
        self.assertEqual(state[4][2], k1)
        self.assertEqual(state[0][2], k2)
        self.assertEqual(state[1][2], k3)

        self.assertEqual(ht.get(k1), "first")
        self.assertEqual(ht.get(k2), "second")
        self.assertEqual(ht.get(k3), "third")

    def test_delete_tombstone_keeps_cluster_searchable(self):
        cap = 7
        ht = LinearProbingHashTable(capacity=cap, auto_resize=False)
        k1, k2, k3 = _find_keys_with_hash(5, cap, 3)
        ht.put(k1, 1)
        ht.put(k2, 2)
        ht.put(k3, 3)

        # 클러스터 중간(k2)을 삭제해도 뒤쪽(k3) 조회가 끊기지 않아야 한다.
        self.assertTrue(ht.delete(k2))
        self.assertFalse(ht.contains(k2))
        self.assertEqual(ht.get(k3), 3)

        # 새 키 삽입 시 삭제된 tombstone 슬롯을 재사용할 수 있어야 한다.
        k4 = _find_keys_with_hash(5, cap, 4)[3]
        ht.put(k4, 4)
        self.assertEqual(ht.get(k4), 4)
        self.assertEqual(ht.get(k3), 3)

    def test_full_table_overflow_and_update_existing(self):
        cap = 4
        ht = LinearProbingHashTable(capacity=cap, auto_resize=False)
        for i in range(cap):
            ht.put(f"u{i}", i)

        # 기존 키 갱신은 가득 찬 상태에서도 성공해야 한다.
        ht.put("u0", 999)
        self.assertEqual(ht.get("u0"), 999)

        # 새 키 삽입은 OverflowError를 발생시켜야 한다.
        with self.assertRaises(OverflowError):
            ht.put("overflow-key", 1)

        # 없는 키 조회 시 무한 루프에 빠지지 않고 None을 반환해야 한다.
        self.assertIsNone(ht.get("not-present"))

    def test_auto_resize_preserves_all_entries(self):
        ht = LinearProbingHashTable(capacity=4, max_load_factor=0.5, auto_resize=True)
        for i in range(120):
            ht.put(f"lp-{i}", i * 10)
        self.assertEqual(len(ht), 120)
        self.assertLessEqual(ht.load_factor(), 0.5)
        for i in range(120):
            self.assertEqual(ht.get(f"lp-{i}"), i * 10)

    def test_common_interface_find_in_len_load_factor(self):
        from src.hash_table import HashTable
        for cls in (HashTable, LinearProbingHashTable):
            ht = cls(capacity=8, auto_resize=False)
            ht.put("alpha", 100)
            self.assertEqual(len(ht), 1)
            self.assertIn("alpha", ht)
            self.assertNotIn("beta", ht)
            self.assertAlmostEqual(ht.load_factor(), 1 / 8)
            found, val, probes = ht.find("alpha")
            self.assertTrue(found)
            self.assertEqual(val, 100)
            self.assertGreaterEqual(probes, 1)
            found_m, val_m, _ = ht.find("missing")
            self.assertFalse(found_m)
            self.assertIsNone(val_m)


if __name__ == "__main__":
    unittest.main()

import unittest

from src.hash_table import HashTable, explain_horner_hash, horner_hash


class TestHashTable(unittest.TestCase):
    def test_horner_hash_and_explanation(self):
        # 'a' -> ord('a')=97, 'b' -> ord('b')=98
        # h1 = (31*0 + 97) % 16 = 1; h2 = (31*1 + 98) % 16 = 129 % 16 = 1
        self.assertEqual(horner_hash("ab", 16), 1)
        steps = explain_horner_hash("ab", 16)
        self.assertEqual(steps, [("a", 97, 0, 1), ("b", 98, 1, 1)])

    def test_put_get_update_delete(self):
        ht = HashTable(capacity=4, auto_resize=False)
        ht.put("k1", "v1")
        ht.put("k2", "v2")
        self.assertEqual(len(ht), 2)
        self.assertEqual(ht.get("k1"), "v1")
        self.assertTrue(ht.contains("k2"))
        self.assertIsNone(ht.get("missing"))

        ht.put("k1", "v1-updated")
        self.assertEqual(ht.get("k1"), "v1-updated")
        self.assertEqual(len(ht), 2)

        self.assertTrue(ht.delete("k1"))
        self.assertFalse(ht.delete("k1"))
        self.assertFalse(ht.contains("k1"))
        self.assertEqual(len(ht), 1)

    def test_collision_chaining(self):
        # M=4 고정으로 다수 키 충돌을 강제한다.
        ht = HashTable(capacity=4, auto_resize=False)
        for i in range(40):
            ht.put(f"key-{i}", i)
        self.assertEqual(len(ht), 40)
        for i in range(40):
            self.assertEqual(ht.get(f"key-{i}"), i)

    def test_auto_resize_preserves_all_entries(self):
        ht = HashTable(capacity=4, max_load_factor=0.75, auto_resize=True)
        for i in range(100):
            ht.put(f"item-{i}", f"val-{i}")
        self.assertGreater(ht.capacity, 100)
        self.assertEqual(len(ht), 100)
        for i in range(100):
            self.assertEqual(ht.get(f"item-{i}"), f"val-{i}")


if __name__ == "__main__":
    unittest.main()

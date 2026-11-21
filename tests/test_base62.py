import unittest

from src import base62


class TestBase62(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(base62.encode(0), "0")
        self.assertEqual(base62.decode("0"), 0)

    def test_single_digits_and_boundaries(self):
        self.assertEqual(base62.encode(9), "9")
        self.assertEqual(base62.encode(10), "a")
        self.assertEqual(base62.encode(35), "z")
        self.assertEqual(base62.encode(36), "A")
        self.assertEqual(base62.encode(61), "Z")
        self.assertEqual(base62.encode(62), "10")
        self.assertEqual(base62.encode(62 * 62 - 1), "ZZ")

    def test_roundtrip_large_numbers(self):
        samples = [0, 1, 61, 62, 63, 12345, 999999, 2**32, 2**64 + 123456789]
        for n in samples:
            encoded = base62.encode(n)
            self.assertEqual(base62.decode(encoded), n)

    def test_encode_invalid_inputs(self):
        for bad in (-1, -999, True, False, 3.14, "10", None):
            with self.assertRaises(ValueError):
                base62.encode(bad)

    def test_decode_invalid_inputs(self):
        for bad in ("", " ", "a-b", "hello!", "한글", "0_1", None, 123):
            with self.assertRaises(ValueError):
                base62.decode(bad)


if __name__ == "__main__":
    unittest.main()

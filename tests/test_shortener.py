import unittest

from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable
from src.shortener import UrlShortener


class _ShortenerContractMixin:
    table_factory = None

    def setUp(self):
        self.shortener = UrlShortener(table_factory=self.table_factory, initial_capacity=4)

    def test_shorten_and_expand(self):
        url = "https://yonsei.ac.kr/sc/index.do"
        code = self.shortener.shorten(url)
        self.assertTrue(len(code) >= 1)
        self.assertEqual(self.shortener.expand(code), url)

    def test_duplicate_url_returns_same_code(self):
        url = "https://lec-algorithm.github.io/lecture/"
        c1 = self.shortener.shorten(url)
        c2 = self.shortener.shorten("  " + url + "  ")
        self.assertEqual(c1, c2)
        self.assertEqual(len(self.shortener), 1)

    def test_unknown_code_returns_none(self):
        self.assertIsNone(self.shortener.expand("nonexistent"))
        self.assertIsNone(self.shortener.expand(""))

    def test_invalid_urls_raise_value_error(self):
        bad_urls = [
            "",
            "   ",
            "ftp://example.com/file",
            "example.com/no-scheme",
            "https://",
            "https://exa mple.com/space",
            None,
        ]
        for bad in bad_urls:
            with self.assertRaises(ValueError):
                self.shortener.shorten(bad)

    def test_many_urls_with_resize(self):
        pairs = []
        for i in range(60):
            u = f"https://example.org/docs/{i}"
            c = self.shortener.shorten(u)
            pairs.append((c, u))
        self.assertEqual(len(self.shortener), 60)
        for c, u in pairs:
            self.assertEqual(self.shortener.expand(c), u)


class TestShortenerWithChaining(_ShortenerContractMixin, unittest.TestCase):
    table_factory = HashTable


class TestShortenerWithLinearProbing(_ShortenerContractMixin, unittest.TestCase):
    table_factory = LinearProbingHashTable


if __name__ == "__main__":
    unittest.main()

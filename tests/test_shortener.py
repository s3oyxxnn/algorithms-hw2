import unittest

from src.shortener import URLShortener
from src.linear_probing import LinearProbingTable


class CommonURLShortenerTests:
    table_type = None

    # SPEC 6절: 첫 URL은 "0", 다음 새 URL은 "1"을 받고 기존 URL은 코드를 재사용한다.
    def test_new_urls_receive_sequential_codes_and_duplicate_reuses_code(self):
        shortener = URLShortener(table_type=self.table_type)
        first_url = "https://example.com/first"
        second_url = "https://example.com/second"

        first_code = shortener.shorten(first_url)
        second_code = shortener.shorten(second_url)

        self.assertEqual(first_code, "0")
        self.assertEqual(second_code, "1")
        self.assertEqual(shortener.shorten(first_url), first_code)

    # SPEC 6절: 저장된 코드를 expand하면 원래 URL을 반환한다.
    def test_expand_returns_original_url(self):
        shortener = URLShortener(table_type=self.table_type)
        url = "https://example.com/path"

        code = shortener.shorten(url)

        self.assertEqual(shortener.expand(code), url)

    # SPEC 6절: 등록되지 않은 코드 "zz"를 expand하면 KeyError가 발생한다.
    def test_expand_unknown_code_raises_key_error(self):
        shortener = URLShortener(table_type=self.table_type)

        with self.assertRaises(KeyError):
            shortener.expand("zz")

    # SPEC 6절: ftp 스킴, 내부 공백, 빈 입력, 공백 입력, 호스트 누락, 2049자 URL은 ValueError다.
    def test_invalid_urls_raise_value_error(self):
        too_long_url = "https://example.com/" + "x" * 2029
        self.assertEqual(len(too_long_url), 2049)
        invalid_urls = (
            "ftp://a.com",
            "https://a b.com",
            "",
            "   ",
            "https://",
            too_long_url,
        )
        shortener = URLShortener(table_type=self.table_type)

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    shortener.shorten(url)

    # SPEC 6절: URL 앞뒤 공백은 제거한 뒤 저장하고 검증한다.
    def test_shorten_strips_surrounding_whitespace(self):
        shortener = URLShortener(table_type=self.table_type)
        url = "https://example.com/path"

        code = shortener.shorten(f"  {url}  ")

        self.assertEqual(shortener.expand(code), url)
        self.assertEqual(shortener.shorten(url), code)

    # SPEC 4절: URL이 정확히 2048자이면 정상적으로 단축할 수 있다.
    def test_url_at_maximum_length_is_shortened(self):
        shortener = URLShortener(table_type=self.table_type)
        prefix = "https://example.com/"
        url = prefix + "x" * (2048 - len(prefix))

        self.assertEqual(len(url), 2048)
        code = shortener.shorten(url)

        self.assertEqual(shortener.expand(code), url)


class ChainingURLShortenerTests(CommonURLShortenerTests, unittest.TestCase):
    table_type = "chaining"


class LinearURLShortenerTests(CommonURLShortenerTests, unittest.TestCase):
    table_type = "linear"

    def test_linear_table_type_uses_linear_probing_tables(self):
        shortener = URLShortener(table_type=self.table_type)

        self.assertIsInstance(shortener._url_to_code, LinearProbingTable)
        self.assertIsInstance(shortener._code_to_url, LinearProbingTable)


class URLShortenerTableTypeTests(unittest.TestCase):
    def test_invalid_table_type_raises_value_error(self):
        with self.assertRaises(ValueError):
            URLShortener(table_type="invalid")


if __name__ == "__main__":
    unittest.main()

from urllib.parse import urlsplit

from src.base62 import encode
from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


class URLShortener:
    def __init__(self, table_type="chaining", capacity=8, max_load=0.75):
        if table_type == "chaining":
            table_class = HashTable
        elif table_type == "linear":
            table_class = LinearProbingTable
        else:
            raise ValueError("table_type은 chaining 또는 linear여야 합니다.")

        self.table_type = table_type
        self._url_to_code = table_class(capacity=capacity, max_load=max_load)
        self._code_to_url = table_class(capacity=capacity, max_load=max_load)
        self._next_id = 0

    def shorten(self, url):
        normalized_url = self._normalize_url(url)
        if normalized_url in self._url_to_code:
            return self._url_to_code[normalized_url]

        code = encode(self._next_id)
        self._next_id += 1
        self._url_to_code[normalized_url] = code
        self._code_to_url[code] = normalized_url
        return code

    def expand(self, code):
        return self._code_to_url[code]

    @staticmethod
    def _normalize_url(url):
        if not isinstance(url, str):
            raise ValueError("URL은 문자열이어야 합니다.")

        normalized_url = url.strip()
        if not normalized_url:
            raise ValueError("URL은 비어 있을 수 없습니다.")
        if len(normalized_url) > 2048:
            raise ValueError("URL은 2048자를 넘을 수 없습니다.")
        if any(character.isspace() for character in normalized_url):
            raise ValueError("URL 중간에는 공백을 포함할 수 없습니다.")

        try:
            parsed_url = urlsplit(normalized_url)
            host = parsed_url.hostname
            parsed_url.port
        except ValueError as error:
            raise ValueError("잘못된 URL입니다.") from error

        if parsed_url.scheme.lower() not in ("http", "https") or not host:
            raise ValueError("URL은 호스트가 있는 HTTP 또는 HTTPS 주소여야 합니다.")

        return normalized_url

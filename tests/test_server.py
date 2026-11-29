import re
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

from src.server import make_server
from src.shortener import URLShortener


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = URLShortener()
        self.server = make_server(port=0, shortener=self.shortener)
        self.server_thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.server_thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.opener = urllib.request.build_opener(NoRedirectHandler())

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join(timeout=2)

    def request(self, path, method="GET", form=None, headers=None):
        data = None
        if form is not None:
            data = urllib.parse.urlencode(form).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=headers or {},
            method=method,
        )
        try:
            response = self.opener.open(request)
        except urllib.error.HTTPError as error:
            response = error

        with response:
            body = response.read().decode("utf-8")
            return response.status, response.headers, body

    def test_homepage_shows_url_input_form(self):
        status, _, body = self.request("/")

        self.assertEqual(status, 200)
        self.assertRegex(body, re.compile(r"<form\b", re.IGNORECASE))
        self.assertRegex(body, re.compile(r'name=["\']url["\']', re.IGNORECASE))

    def test_shorten_post_shows_short_link(self):
        status, _, body = self.request(
            "/shorten",
            method="POST",
            form={"url": "https://google.com"},
        )

        self.assertEqual(status, 200)
        self.assertIn(f"{self.base_url}/0", body)

    def test_invalid_url_shows_error_in_form(self):
        _, _, body = self.request(
            "/shorten",
            method="POST",
            form={"url": "ftp://a.com"},
        )

        self.assertRegex(body, re.compile(r"<form\b", re.IGNORECASE))
        self.assertRegex(body, re.compile(r"error|오류", re.IGNORECASE))

    def test_known_code_redirects_without_following_redirect(self):
        original_url = "https://google.com"
        code = self.shortener.shorten(original_url)

        status, headers, _ = self.request(f"/{code}")

        self.assertEqual(status, 302)
        self.assertEqual(headers.get("Location"), original_url)

    def test_unknown_code_returns_not_found(self):
        status, _, _ = self.request("/zz")

        self.assertEqual(status, 404)

    def test_forwarded_headers_are_used_for_short_link(self):
        status, _, body = self.request(
            "/shorten",
            method="POST",
            form={"url": "https://google.com"},
            headers={
                "X-Forwarded-Proto": "https",
                "X-Forwarded-Host": "example.app.github.dev",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn("https://example.app.github.dev/0", body)

    def test_host_header_is_used_when_forwarded_headers_are_absent(self):
        status, _, body = self.request(
            "/shorten",
            method="POST",
            form={"url": "https://google.com"},
            headers={"Host": "example.test"},
        )

        self.assertEqual(status, 200)
        self.assertIn("http://example.test/0", body)

    def test_table_shows_eight_buckets_collision_chain_and_horner_details(self):
        for url in ("https://yonsei.ac.kr", "https://google.com"):
            self.request("/shorten", method="POST", form={"url": url})

        status, _, body = self.request("/table")

        self.assertEqual(status, 200)
        bucket_labels = re.findall(
            r"(?:버킷|bucket)\s*([0-7])\b",
            body,
            re.IGNORECASE,
        )
        self.assertCountEqual(bucket_labels, [str(index) for index in range(8)])

        bucket_three = re.search(
            r"(?:버킷|bucket)\s*3\b(.*?)(?=(?:버킷|bucket)\s*[0-7]\b|$)",
            body,
            re.IGNORECASE | re.DOTALL,
        )
        self.assertIsNotNone(bucket_three)
        bucket_contents = bucket_three.group(1)
        self.assertIn("https://yonsei.ac.kr", bucket_contents)
        self.assertIn("https://google.com", bucket_contents)
        self.assertIn("→", bucket_contents)

        detail_contents = re.findall(
            r"<details\b[^>]*>(.*?)</details>",
            body,
            re.IGNORECASE | re.DOTALL,
        )
        self.assertTrue(detail_contents)
        self.assertTrue(
            any(
                "31" in details
                and "104" in details
                and "%" in details
                and "=" in details
                for details in detail_contents
            )
        )

    def assert_navigation_links(self, body):
        navigation = re.search(
            r"<nav\b[^>]*>(.*?)</nav>",
            body,
            re.IGNORECASE | re.DOTALL,
        )
        self.assertIsNotNone(navigation)
        navigation_body = navigation.group(1)
        labels = (
            "기본 홈",
            "기본 해시 테이블",
            "선형 탐지 홈",
            "선형 탐지 테이블",
        )
        paths = ("/", "/table", "/linear", "/linear/table")

        for label, path in zip(labels, paths):
            with self.subTest(label=label):
                self.assertIn(label, navigation_body)
                self.assertIn(f'href="{path}"', navigation_body)

    def test_linear_homepage_shows_form_and_navigation(self):
        status, _, body = self.request("/linear")

        self.assertEqual(status, 200)
        self.assertRegex(body, re.compile(r"<form\b", re.IGNORECASE))
        self.assertRegex(body, re.compile(r'name=["\']url["\']', re.IGNORECASE))
        self.assertIn('action="/linear/shorten"', body)
        self.assert_navigation_links(body)

    def test_linear_shorten_and_expand_routes(self):
        status, _, body = self.request(
            "/linear/shorten",
            method="POST",
            form={"url": "https://google.com"},
        )

        self.assertEqual(status, 200)
        self.assertIn(f"{self.base_url}/linear/s/0", body)
        self.assert_navigation_links(body)

        status, headers, _ = self.request("/linear/s/0")

        self.assertEqual(status, 302)
        self.assertEqual(headers.get("Location"), "https://google.com")

        status, _, body = self.request("/linear/s/unknown")

        self.assertEqual(status, 404)
        self.assert_navigation_links(body)

    def test_default_and_linear_shorteners_have_independent_codes(self):
        default_status, _, default_body = self.request(
            "/shorten",
            method="POST",
            form={"url": "https://example.com/default"},
        )
        linear_status, _, linear_body = self.request(
            "/linear/shorten",
            method="POST",
            form={"url": "https://example.com/linear"},
        )

        self.assertEqual(default_status, 200)
        self.assertEqual(linear_status, 200)
        self.assertIn(f"{self.base_url}/0", default_body)
        self.assertIn(f"{self.base_url}/linear/s/0", linear_body)

    def test_linear_table_shows_probe_slots_horner_details_and_navigation(self):
        urls = (
            "https://naver.com",
            "https://google.com",
            "https://yonsei.ac.kr",
            "https://github.com",
        )
        for url in urls:
            self.request(
                "/linear/shorten",
                method="POST",
                form={"url": url},
            )

        status, _, body = self.request("/linear/table")

        self.assertEqual(status, 200)
        bucket_labels = re.findall(
            r"(?:버킷|bucket)\s*([0-7])\b",
            body,
            re.IGNORECASE,
        )
        self.assertCountEqual(bucket_labels, [str(index) for index in range(8)])
        self.assert_navigation_links(body)

        expected_buckets = (
            (3, "https://google.com", "3"),
            (4, "https://naver.com", "4"),
            (5, "https://yonsei.ac.kr", "3\\s*→\\s*4\\s*→\\s*5"),
            (6, "https://github.com", "5\\s*→\\s*6"),
        )
        for bucket_index, url, probe_sequence in expected_buckets:
            with self.subTest(bucket=bucket_index, url=url):
                bucket = re.search(
                    rf"(?:버킷|bucket)\s*{bucket_index}\b(.*?)"
                    rf"(?=(?:버킷|bucket)\s*[0-7]\b|$)",
                    body,
                    re.IGNORECASE | re.DOTALL,
                )
                self.assertIsNotNone(bucket)
                self.assertIn(url, bucket.group(1))
                self.assertRegex(bucket.group(1), re.compile(probe_sequence))
                self.assertRegex(
                    bucket.group(1),
                    re.compile(r"<details\b", re.IGNORECASE),
                )


if __name__ == "__main__":
    unittest.main()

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


if __name__ == "__main__":
    unittest.main()

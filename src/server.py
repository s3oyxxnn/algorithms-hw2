import argparse
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlsplit

from src.shortener import URLShortener


def _page(title, content):
    return (
        "<!doctype html>"
        '<html lang="ko"><head><meta charset="utf-8">'
        f"<title>{html.escape(title)}</title></head><body>"
        '<nav><a href="/">기본 홈</a> | '
        '<a href="/table">기본 해시 테이블</a> | '
        '<a href="/linear">선형 탐지 홈</a> | '
        '<a href="/linear/table">선형 탐지 테이블</a></nav>'
        f"<main><h1>{html.escape(title)}</h1>{content}</main>"
        "</body></html>"
    )


def _form(url="", error="", action="/shorten"):
    error_content = ""
    if error:
        error_content = f'<p class="error">{html.escape(error)}</p>'
    content = (
        f"{error_content}"
        f'<form method="post" action="{html.escape(action, quote=True)}">'
        '<label for="url">URL</label> '
        f'<input id="url" name="url" type="url" '
        f'value="{html.escape(url, quote=True)}" required>'
        '<button type="submit">단축하기</button></form>'
    )
    return _page("URL 단축기", content)


def _horner_details(key, capacity):
    steps = []
    value = 0
    for character in key:
        codepoint = ord(character)
        next_value = (31 * value + codepoint) % capacity
        steps.append(
            "<li>"
            f"{html.escape(character)} (코드 {codepoint}): "
            f"({value}*31+{codepoint}) % {capacity} = {next_value}"
            "</li>"
        )
        value = next_value
    return (
        "<details><summary>호너 해시 계산 과정</summary>"
        f"<ol>{''.join(steps)}</ol></details>"
    )


def _table_page(shortener):
    table = shortener._url_to_code
    buckets = []
    for index in range(table.capacity):
        nodes = []
        for key in table.bucket(index):
            code = table[key]
            nodes.append(
                '<div class="node">'
                f"<code>{html.escape(key)}</code> "
                f"(코드: {html.escape(code)})"
                f"{_horner_details(key, table.capacity)}"
                "</div>"
            )
        node_chain = (
            ' <span class="chain-arrow">→</span> '.join(nodes)
            if nodes
            else "비어 있음"
        )
        buckets.append(
            f'<section class="bucket"><h2>버킷 {index}</h2>'
            f'<div class="bucket-chain">{node_chain}</div></section>'
        )
    return _page("기본 해시 테이블", "".join(buckets))


class ShortenerHandler(BaseHTTPRequestHandler):
    def _send_html(self, status, document):
        body = document.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_not_found(self):
        self._send_html(
            404,
            _page("404 - 찾을 수 없음", "<p>요청한 페이지가 없습니다.</p>"),
        )

    def _request_path(self):
        return urlsplit(self.path).path

    def _short_url(self, code, path_prefix="/"):
        forwarded_proto = self.headers.get("X-Forwarded-Proto")
        scheme = (
            forwarded_proto.split(",", 1)[0].strip()
            if forwarded_proto
            else "http"
        )
        if not scheme:
            scheme = "http"

        forwarded_host = self.headers.get("X-Forwarded-Host")
        if forwarded_host:
            host = forwarded_host.split(",", 1)[0].strip()
        else:
            host = self.headers.get("Host", "localhost")

        return f"{scheme}://{host}{path_prefix}{code}"

    def _linear_table_page(self):
        shortener = self.server.linear_shortener
        table = shortener._url_to_code
        buckets = []
        for index, entry in enumerate(table._slots):
            nodes = []
            if entry is not None:
                key, code = entry
                short_url = self._short_url(code, "/linear/s/")
                probe_sequence = " → ".join(
                    str(slot) for slot in table.probe_sequence(key)
                )
                nodes.append(
                    '<div class="node">'
                    f"<p>URL: <code>{html.escape(key)}</code></p>"
                    f"<p>코드: <code>{html.escape(code)}</code></p>"
                    f'<p>짧은 링크: <a href="{html.escape(short_url, quote=True)}">'
                    f"{html.escape(short_url)}</a></p>"
                    f"<p>들여다본 칸 목록: {probe_sequence}</p>"
                    f"{_horner_details(key, table.capacity)}"
                    "</div>"
                )
            contents = "".join(nodes) if nodes else "비어 있음"
            buckets.append(
                f'<section class="bucket"><h2>버킷 {index}</h2>'
                f'<div class="bucket-chain">{contents}</div></section>'
            )
        return _page("선형 탐지 테이블", "".join(buckets))

    def do_GET(self):
        path = self._request_path()
        if path == "/":
            self._send_html(200, _form())
            return
        if path == "/table":
            self._send_html(200, _table_page(self.server.shortener))
            return
        if path == "/linear":
            self._send_html(200, _form(action="/linear/shorten"))
            return
        if path == "/linear/table":
            self._send_html(200, self._linear_table_page())
            return
        if path.startswith("/linear/s/"):
            code = path[len("/linear/s/"):]
            if not code or "/" in code:
                self._send_not_found()
                return
            try:
                url = self.server.linear_shortener.expand(code)
            except KeyError:
                self._send_not_found()
                return

            self.send_response(302)
            self.send_header("Location", url)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path.startswith("/") and path.count("/") == 1 and len(path) > 1:
            code = path[1:]
            try:
                url = self.server.shortener.expand(code)
            except KeyError:
                self._send_not_found()
                return

            self.send_response(302)
            self.send_header("Location", url)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._send_not_found()

    def do_POST(self):
        path = self._request_path()
        if path == "/shorten":
            shortener = self.server.shortener
            form_action = "/shorten"
            short_url_prefix = "/"
        elif path == "/linear/shorten":
            shortener = self.server.linear_shortener
            form_action = "/linear/shorten"
            short_url_prefix = "/linear/s/"
        else:
            self._send_not_found()
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_html(
                400,
                _page("잘못된 요청", "<p>요청 본문을 읽을 수 없습니다.</p>"),
            )
            return
        if content_length < 0:
            self._send_html(
                400,
                _page("잘못된 요청", "<p>요청 본문을 읽을 수 없습니다.</p>"),
            )
            return

        form_data = self.rfile.read(content_length).decode("utf-8", errors="replace")
        url = ""
        for name, value in parse_qsl(form_data, keep_blank_values=True):
            if name == "url":
                url = value
                break

        try:
            code = shortener.shorten(url)
        except ValueError as error:
            self._send_html(200, _form(url, str(error), action=form_action))
            return

        short_url = self._short_url(code, short_url_prefix)
        original_url = shortener.expand(code)
        content = (
            f"<p>입력한 URL: <code>{html.escape(original_url)}</code></p>"
            f'<p>짧은 링크: <a href="{html.escape(short_url, quote=True)}">'
            f"{html.escape(short_url)}</a></p>"
        )
        self._send_html(200, _page("단축 결과", content))


def make_server(port=8000, shortener=None):
    server = HTTPServer(("", port), ShortenerHandler)
    server.shortener = (
        shortener if shortener is not None else URLShortener(capacity=8)
    )
    server.linear_shortener = URLShortener(
        table_type="linear",
        capacity=8,
    )
    return server


def main():
    parser = argparse.ArgumentParser(description="URL 단축기 웹 서버")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    server = make_server(port=args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

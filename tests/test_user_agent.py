"""Check request-local user agents without accessing external websites."""

import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import pytest
from urllib3 import HTTPResponse

from courlan import check_url
from courlan.network import redirection_test


@contextmanager
def _server():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            agent = self.headers.get("User-Agent")
            seen.append((self.command, self.path, agent))
            if agent != "ResearchCrawler/1.0":
                self.send_response(403)
            elif self.path == "/fallback":
                self.send_response(500)
            elif self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "/article")
            else:
                self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            agent = self.headers.get("User-Agent")
            seen.append((self.command, self.path, agent))
            self.send_response(200 if agent == "ResearchCrawler/1.0" else 403)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", seen
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.mark.parametrize("path", ["/article", "/redirect"])
def test_custom_user_agent_reaches_the_server(path):
    with _server() as (base, seen):
        assert (
            redirection_test(base + path, user_agent="ResearchCrawler/1.0")
            == base + "/article"
        )
        assert all(agent == "ResearchCrawler/1.0" for _, _, agent in seen)


def test_custom_user_agent_does_not_change_later_requests():
    with _server() as (base, seen):
        redirection_test(base + "/article", user_agent="ResearchCrawler/1.0")
        with pytest.raises(ValueError):
            redirection_test(base + "/article")
        assert seen[-1][2] != "ResearchCrawler/1.0"


def test_check_url_accepts_a_request_local_user_agent():
    with patch("courlan.network.HTTP_POOL.request") as request:
        request.return_value = HTTPResponse(status=200)
        assert check_url(
            "https://example.org/article",
            with_redirects=True,
            user_agent="ResearchCrawler/1.0",
        ) == ("https://example.org/article", "example.org")
        assert (
            request.call_args.kwargs["headers"]["User-Agent"] == "ResearchCrawler/1.0"
        )


def test_custom_user_agent_reaches_get_fallback():
    with _server() as (base, seen):
        assert (
            redirection_test(base + "/fallback", user_agent="ResearchCrawler/1.0")
            == base + "/fallback"
        )
        assert [(method, path) for method, path, _ in seen] == [
            ("HEAD", "/fallback"),
            ("GET", "/fallback"),
        ]
        assert all(agent == "ResearchCrawler/1.0" for _, _, agent in seen)

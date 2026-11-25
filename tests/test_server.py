import http.client
import os
import threading
import unittest
from http.server import HTTPServer
from urllib.parse import urlencode

from src.server import ShortenerStore, make_handler


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["SHORTENER_QUIET"] = "1"
        cls.store = ShortenerStore(initial_capacity=8)
        cls.server = HTTPServer(("127.0.0.1", 0), make_handler(cls.store))
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _request(self, method: str, path: str, body: str = "", headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        req_headers = headers if headers is not None else {}
        conn.request(method, path, body=body.encode("utf-8"), headers=req_headers)
        resp = conn.getresponse()
        data = resp.read().decode("utf-8")
        hdrs = resp.getheaders()
        conn.close()
        return resp.status, hdrs, data

    def test_shorten_redirect_proxy_and_table_views(self):
        target_url = "https://yonsei.ac.kr/engineering"
        form = urlencode([("url", target_url)])
        status, _, body = self._request(
            "POST",
            "/shorten",
            body=form,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Forwarded-Proto": "https",
                "X-Forwarded-Host": "demo-8000.app.github.dev",
            },
        )
        self.assertEqual(status, 200)
        self.assertIn("https://demo-8000.app.github.dev/1", body)

        # 리다이렉트 확인
        status, hdrs, _ = self._request("GET", "/1")
        self.assertEqual(status, 302)
        loc = next((v for k, v in hdrs if k.lower() == "location"), None)
        self.assertEqual(loc, target_url)

        # /table 체이닝 & 선형탐지 뷰 및 호너 해시 계산 근거 확인
        status_c, _, body_c = self._request("GET", "/table?mode=chaining")
        self.assertEqual(status_c, 200)
        self.assertIn("개별 체이닝", body_c)
        self.assertIn("ord(1)", body_c)

        status_l, _, body_l = self._request("GET", "/table?mode=linear")
        self.assertEqual(status_l, 200)
        self.assertIn("선형 탐지", body_l)
        self.assertIn("OCCUPIED", body_l)

    def test_invalid_url_and_not_found(self):
        form = urlencode([("url", "not-a-valid-url")])
        status, _, body = self._request(
            "POST",
            "/shorten",
            body=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(status, 400)
        self.assertIn("입력 오류", body)

        status_404, _, _ = self._request("GET", "/zzzzz")
        self.assertEqual(status_404, 404)

    def test_table_collision_highlight_both_modes(self):
        # 26개 URL 등록 시 base62 코드 '1'(ord=49)과 'q'(ord=113, 113-49=64)가 M=64에서 반드시 충돌
        for i in range(2, 27):
            form = urlencode([("url", f"https://example.org/collision-proof/{i}")])
            status, _, _ = self._request(
                "POST",
                "/shorten",
                body=form,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            self.assertEqual(status, 200)

        status_c, _, body_c = self._request("GET", "/table?mode=chaining")
        self.assertEqual(status_c, 200)
        self.assertIn("충돌 (", body_c)
        self.assertIn("ord(q)[113]", body_c)

        status_l, _, body_l = self._request("GET", "/table?mode=linear")
        self.assertEqual(status_l, 200)
        self.assertIn("충돌 이동 (+", body_l)
        self.assertIn("ord(q)[113]", body_l)


if __name__ == "__main__":
    unittest.main()

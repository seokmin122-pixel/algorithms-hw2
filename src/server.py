"""URL 단축기 웹 서버 (Python 표준 http.server 전용).

- `make serve` -> `python3 src/server.py --port 8000`
- Codespaces 등 프록시 환경에서 `X-Forwarded-Proto` / `X-Forwarded-Host` 헤더를 우선 사용한다.
- `/table`에서 개별 체이닝과 선형 탐지 해시 테이블의 내부 상태 및 호너 해시 계산 근거를 시각화한다.
- src/ 규칙 준수: dict, set, 내장 hash()를 전혀 사용하지 않는다.
"""

import argparse
import html
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlparse

# `python3 src/server.py` 직접 실행 시 프로젝트 루트를 sys.path에 추가
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.hash_table import HORNER_BASE, HashTable, explain_horner_hash
from src.linear_probing import LinearProbingHashTable
from src.shortener import UrlShortener


class ShortenerStore:
    """웹 서버가 두 해시 테이블 구현체(체이닝·선형탐지)를 동시에 비교 표시하도록 관리."""

    def __init__(self, initial_capacity: int = 8, default_mode: str = "chaining"):
        self.chaining = UrlShortener(table_factory=HashTable, initial_capacity=initial_capacity)
        self.linear = UrlShortener(table_factory=LinearProbingHashTable, initial_capacity=initial_capacity)
        self.active_mode = "linear" if default_mode == "linear" else "chaining"

    def shorten(self, url: str) -> str:
        code_c = self.chaining.shorten(url)
        self.linear.shorten(url)
        return code_c

    def expand(self, code: str):
        if self.active_mode == "linear":
            return self.linear.expand(code)
        return self.chaining.expand(code)

    def current_shortener(self) -> UrlShortener:
        if self.active_mode == "linear":
            return self.linear
        return self.chaining


def _lookup_pair(pairs: list, target_key: str, default: str = "") -> str:
    for k, v in pairs:
        if k == target_key:
            return v
    return default


def _format_horner_formula(key: str, table_size: int) -> str:
    steps = explain_horner_hash(key, table_size)
    parts = []
    for ch, code, prev_h, next_h in steps:
        parts.append(f"({HORNER_BASE}*{prev_h}+ord({html.escape(ch)})[{code}])%{table_size}={next_h}")
    return " → ".join(parts) if parts else "0"


def _page_shell(title: str, body: str) -> bytes:
    doc = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Malgun Gothic", sans-serif; max-width: 960px; margin: 28px auto; padding: 0 18px; color: #111827; background: #f8fafc; }}
  h1 {{ font-size: 24px; margin-bottom: 6px; }}
  .nav {{ display: flex; gap: 12px; margin-bottom: 18px; font-size: 14px; }}
  .nav a {{ color: #0f4c5c; text-decoration: none; font-weight: 700; padding: 6px 12px; background: #e2e8f0; border-radius: 6px; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 18px; margin-bottom: 16px; }}
  form.row {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  input[type=text] {{ flex: 1; min-width: 260px; padding: 10px 12px; border: 1px solid #94a3b8; border-radius: 6px; font-size: 14px; }}
  button {{ padding: 10px 16px; border: 0; border-radius: 6px; background: #0f4c5c; color: #fff; font-weight: 700; cursor: pointer; }}
  .ok {{ background: #ecfdf5; border: 1px solid #6ee7b7; padding: 12px; border-radius: 8px; margin-top: 12px; }}
  .err {{ background: #fef2f2; border: 1px solid #fca5a5; color: #991b1b; padding: 12px; border-radius: 8px; margin-top: 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 7px 9px; text-align: left; vertical-align: top; }}
  th {{ background: #e6f2f6; color: #0e4456; }}
  code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-family: Consolas, monospace; font-size: 12px; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 99px; font-size: 11px; font-weight: 700; }}
  .b-occ {{ background: #dbeafe; color: #1e40af; }}
  .b-emp {{ background: #f1f5f9; color: #64748b; }}
  .b-del {{ background: #fee2e2; color: #991b1b; }}
  .b-col {{ background: #fef3c7; color: #92400e; margin-left: 4px; }}
  tr.row-col {{ background: #fffbeb; }}
  .tabs {{ display: flex; gap: 8px; margin-bottom: 12px; }}
  .tabs a {{ padding: 6px 12px; border-radius: 6px; text-decoration: none; font-weight: 700; border: 1px solid #cbd5e1; color: #334155; background: #fff; }}
  .tabs a.active {{ background: #0f4c5c; color: #fff; border-color: #0f4c5c; }}
  .formula {{ font-size: 11.5px; color: #475569; word-break: break-all; }}
</style>
</head>
<body>
  <div class="nav">
    <a href="/">URL 단축기 홈</a>
    <a href="/table?mode=chaining">해시 테이블 보기 (개별 체이닝)</a>
    <a href="/table?mode=linear">해시 테이블 보기 (선형 탐지)</a>
  </div>
  {body}
</body>
</html>"""
    return doc.encode("utf-8")


def make_handler(store: ShortenerStore):
    """주어진 ShortenerStore를 바인딩한 HTTP 요청 핸들러 클래스를 반환한다."""

    class ShortenerHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            # 테스트 실행 시 불필요한 stderr 소음을 줄이되 기본 동작은 유지
            if os.environ.get("SHORTENER_QUIET") == "1":
                return
            super().log_message(fmt, *args)

        def _base_url(self) -> str:
            proto = self.headers.get("X-Forwarded-Proto")
            if proto:
                proto = proto.split(",")[0].strip()
            else:
                proto = "http"

            host = self.headers.get("X-Forwarded-Host")
            if host:
                host = host.split(",")[0].strip()
            else:
                host = self.headers.get("Host") or f"localhost:{self.server.server_port}"
            return f"{proto}://{host}"

        def _send_html(self, status: int, title: str, body: str) -> None:
            payload = _page_shell(title, body)
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _render_home(self, message_html: str = "", status: int = 200) -> None:
            base = self._base_url()
            rows_html = []
            for code, orig_url in store.chaining.recent_entries():
                short_link = f"{base}/{code}"
                rows_html.append(
                    f"<tr><td><a href='/{html.escape(code)}'><code>{html.escape(short_link)}</code></a></td>"
                    f"<td>{html.escape(orig_url)}</td></tr>"
                )
            table_html = (
                "<table><thead><tr><th>단축 주소</th><th>원본 URL</th></tr></thead><tbody>"
                + "".join(rows_html)
                + "</tbody></table>"
                if rows_html
                else "<p>아직 등록된 URL이 없습니다.</p>"
            )
            body = f"""
            <div class="card">
              <h1>URL 단축기 (직접 구현한 해시 테이블)</h1>
              <p>Python 표준 모듈만 사용하며 <code>dict</code>/<code>set</code>/내장 <code>hash()</code> 없이 동작합니다.</p>
              <form class="row" method="POST" action="/shorten">
                <input type="text" name="url" placeholder="https://example.com/long/path" required>
                <button type="submit">단축하기</button>
              </form>
              {message_html}
            </div>
            <div class="card">
              <h2>등록된 URL 목록 ({len(store.chaining)}건)</h2>
              {table_html}
            </div>
            """
            self._send_html(status, "URL 단축기", body)

        def _render_table(self, mode: str) -> None:
            selected = "linear" if mode == "linear" else "chaining"
            store.active_mode = selected
            shortener = store.linear if selected == "linear" else store.chaining
            tbl = shortener.code_table
            cap = tbl.capacity
            cnt = len(tbl)
            alpha = tbl.load_factor()

            tabs = (
                f'<div class="tabs">'
                f'<a class="{"active" if selected == "chaining" else ""}" href="/table?mode=chaining">개별 체이닝 (HashTable)</a>'
                f'<a class="{"active" if selected == "linear" else ""}" href="/table?mode=linear">선형 탐지 (LinearProbingHashTable)</a>'
                f'</div>'
            )

            if selected == "chaining":
                rows = []
                collided_buckets = 0
                max_chain = 0
                for idx, chain in tbl.inspect_state():
                    if not chain:
                        rows.append(f"<tr><td><code>{idx}</code></td><td><span class='badge b-emp'>EMPTY</span></td><td>-</td></tr>")
                    else:
                        if len(chain) > max_chain:
                            max_chain = len(chain)
                        is_col = len(chain) >= 2
                        if is_col:
                            collided_buckets += 1
                        col_badge = f"<span class='badge b-col'>충돌 ({len(chain)}개)</span>" if is_col else ""
                        row_cls = " class='row-col'" if is_col else ""
                        nodes = []
                        formulas = []
                        for k, v in chain:
                            nodes.append(f"<code>{html.escape(k)}</code> → {html.escape(str(v))}")
                            formulas.append(f"<b>{html.escape(k)}</b>: {_format_horner_formula(k, cap)}")
                        rows.append(
                            f"<tr{row_cls}><td><code>{idx}</code>{col_badge}</td>"
                            f"<td>{' &rarr; '.join(nodes)}</td>"
                            f"<td class='formula'>{'<br>'.join(formulas)}</td></tr>"
                        )
                grid_html = (
                    "<table><thead><tr><th style='width:13%'>버킷</th><th style='width:39%'>연결 리스트 체인</th>"
                    "<th style='width:48%'>호너 해시 계산 근거 (base=31)</th></tr></thead><tbody>"
                    + "".join(rows)
                    + "</tbody></table>"
                )
                extra_stat = f" · 충돌 버킷 <code>{collided_buckets}개</code> · 최대 체인 <code>{max_chain}</code>"
                title_label = "개별 체이닝 (Separate Chaining)"
            else:
                rows = []
                displaced_cnt = 0
                max_dist = 0
                for idx, st, k, v, home, dist in tbl.inspect_state():
                    if st == "EMPTY":
                        rows.append(
                            f"<tr><td><code>{idx}</code></td><td><span class='badge b-emp'>EMPTY</span></td>"
                            f"<td>-</td><td>-</td><td>-</td></tr>"
                        )
                    elif st == "DELETED":
                        rows.append(
                            f"<tr><td><code>{idx}</code></td><td><span class='badge b-del'>DELETED</span></td>"
                            f"<td>&lt;tombstone&gt;</td><td>-</td><td>-</td></tr>"
                        )
                    else:
                        is_col = dist > 0
                        if is_col:
                            displaced_cnt += 1
                            if dist > max_dist:
                                max_dist = dist
                        col_badge = f"<span class='badge b-col'>충돌 이동 (+{dist})</span>" if is_col else ""
                        row_cls = " class='row-col'" if is_col else ""
                        rows.append(
                            f"<tr{row_cls}><td><code>{idx}</code></td><td><span class='badge b-occ'>OCCUPIED</span></td>"
                            f"<td><code>{html.escape(k)}</code> → {html.escape(str(v))}</td>"
                            f"<td>초기 <code>{home}</code> → <code>{idx}</code>{col_badge}</td>"
                            f"<td class='formula'>{_format_horner_formula(k, cap)}</td></tr>"
                        )
                grid_html = (
                    "<table><thead><tr><th style='width:7%'>슬롯</th><th style='width:11%'>상태</th>"
                    "<th style='width:28%'>저장 항목</th><th style='width:19%'>초기 버킷·탐지</th>"
                    "<th style='width:35%'>호너 해시 계산 근거 (base=31)</th></tr></thead><tbody>"
                    + "".join(rows)
                    + "</tbody></table>"
                )
                extra_stat = f" · 충돌 이동 키 <code>{displaced_cnt}개</code> · 최대 이동 <code>+{max_dist}</code>"
                title_label = "선형 탐지 (Linear Probing)"

            body = f"""
            <div class="card">
              <h1>해시 테이블 내부 상태 — {title_label}</h1>
              {tabs}
              <p>테이블 크기 <code>M = {cap}</code> · 저장 항목 <code>N = {cnt}</code> · 적재율 <code>α = {alpha:.3f}</code>{extra_stat} · 해시 공식 <code>h = (31*h + ord(c)) % M</code></p>
              {grid_html}
            </div>
            """
            self._send_html(200, f"해시 테이블 ({title_label})", body)

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path
            query_pairs = parse_qsl(parsed.query)

            if path == "/" or path == "":
                self._render_home()
                return
            if path == "/table":
                mode = _lookup_pair(query_pairs, "mode", store.active_mode)
                self._render_table(mode)
                return

            code = path.lstrip("/")
            if "/" not in code and code:
                target = store.expand(code)
                if target is not None:
                    self.send_response(302)
                    self.send_header("Location", target)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return

            self._send_html(
                404,
                "404 Not Found",
                f"<div class='card'><h1>404 Not Found</h1><p>단축 코드 <code>{html.escape(code)}</code>를 찾을 수 없습니다.</p></div>",
            )

        def do_POST(self):
            parsed = urlparse(self.path)
            if parsed.path != "/shorten":
                self._send_html(404, "404 Not Found", "<div class='card'><h1>404 Not Found</h1></div>")
                return

            length_raw = self.headers.get("Content-Length", "0")
            try:
                length = int(length_raw)
            except ValueError:
                length = 0
            raw_body = self.rfile.read(max(0, length)).decode("utf-8", errors="replace")
            pairs = parse_qsl(raw_body)
            url = _lookup_pair(pairs, "url", "")

            try:
                code = store.shorten(url)
                short_url = f"{self._base_url()}/{code}"
                msg = (
                    f"<div class='ok'>단축 완료: "
                    f"<a href='/{html.escape(code)}'><code>{html.escape(short_url)}</code></a> "
                    f"(코드: <code>{html.escape(code)}</code>)</div>"
                )
                self._render_home(msg, status=200)
            except ValueError as exc:
                msg = f"<div class='err'>입력 오류: {html.escape(str(exc))}</div>"
                self._render_home(msg, status=400)

    return ShortenerHandler


def run_server(port: int = 8000, host: str = "0.0.0.0", table_mode: str = "chaining") -> None:
    store = ShortenerStore(initial_capacity=8, default_mode=table_mode)
    server = HTTPServer((host, port), make_handler(store))
    print(f"URL 단축기 서버 실행 중 ({store.active_mode}): http://localhost:{port} (종료: Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="URL 단축기 웹 서버")
    parser.add_argument("--port", type=int, default=8000, help="서버 포트 번호 (기본값: 8000)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="바인딩 호스트")
    parser.add_argument(
        "--table",
        choices=("chaining", "linear"),
        default="chaining",
        help="기본 해시 테이블 방식 (chaining 또는 linear)",
    )
    args = parser.parse_args()
    run_server(port=args.port, host=args.host, table_mode=args.table)


if __name__ == "__main__":
    main()

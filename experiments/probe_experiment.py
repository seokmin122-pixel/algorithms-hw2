"""적재율(α = 0.1 ~ 0.9)에 따른 개별 체이닝 vs 선형 탐지 탐지 횟수 비교 실험.

- 외부 라이브러리 없이 Python 표준 모듈만 사용한다.
- 같은 테이블 크기(M = 1009, 소수), 같은 키 집합으로 두 방식의 성공/실패 탐색 비교 횟수를 20회 평균한다.
- 결과물:
  1) experiments/results.csv
  2) experiments/comparison.svg (성공/실패 탐색 실측 곡선 + 이론 곡선 2-패널 비교 그래프)
"""

import csv
import os
import random
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable

TABLE_SIZE = 1009
LOAD_FACTORS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
TRIALS = 20
MISS_QUERIES = 500
BASE_SEED = 20261121


def _make_keys(rng: random.Random, count: int, prefix: str) -> list:
    # 서로 다른 무작위 URL 경로 키 생성 (중복 방지를 위해 인덱스와 난수 결합)
    keys = []
    for i in range(count):
        token = rng.randint(100000, 999999)
        keys.append(f"https://ex.kr/{prefix}/{i}/{token}")
    return keys


def run_experiment() -> list:
    rows = []
    for idx_a, alpha in enumerate(LOAD_FACTORS):
        n_keys = int(round(TABLE_SIZE * alpha))
        real_alpha = n_keys / TABLE_SIZE

        ch_hit_sum = 0.0
        ch_miss_sum = 0.0
        lp_hit_sum = 0.0
        lp_miss_sum = 0.0

        for trial in range(TRIALS):
            rng = random.Random(BASE_SEED + idx_a * 100 + trial)
            present_keys = _make_keys(rng, n_keys, "hit")
            absent_keys = _make_keys(rng, MISS_QUERIES, "miss")

            ch = HashTable(capacity=TABLE_SIZE, auto_resize=False)
            lp = LinearProbingHashTable(capacity=TABLE_SIZE, auto_resize=False)
            for k in present_keys:
                ch.put(k, 1)
                lp.put(k, 1)

            ch_hit_sum += sum(ch.get_with_probes(k)[2] for k in present_keys) / n_keys
            lp_hit_sum += sum(lp.get_with_probes(k)[2] for k in present_keys) / n_keys
            ch_miss_sum += sum(ch.get_with_probes(k)[2] for k in absent_keys) / MISS_QUERIES
            lp_miss_sum += sum(lp.get_with_probes(k)[2] for k in absent_keys) / MISS_QUERIES

        ch_hit_obs = ch_hit_sum / TRIALS
        ch_miss_obs = ch_miss_sum / TRIALS
        lp_hit_obs = lp_hit_sum / TRIALS
        lp_miss_obs = lp_miss_sum / TRIALS

        # 이론 기댓값 (Knuth 1963 / 강의 주제 08)
        ch_hit_th = 1.0 + real_alpha / 2.0
        ch_miss_th = real_alpha
        lp_hit_th = 0.5 * (1.0 + 1.0 / (1.0 - real_alpha))
        lp_miss_th = 0.5 * (1.0 + 1.0 / ((1.0 - real_alpha) ** 2))

        rows.append(
            {
                "alpha": round(alpha, 1),
                "n_keys": n_keys,
                "ch_hit_obs": ch_hit_obs,
                "ch_hit_th": ch_hit_th,
                "ch_miss_obs": ch_miss_obs,
                "ch_miss_th": ch_miss_th,
                "lp_hit_obs": lp_hit_obs,
                "lp_hit_th": lp_hit_th,
                "lp_miss_obs": lp_miss_obs,
                "lp_miss_th": lp_miss_th,
            }
        )
    return rows


def save_csv(rows: list, path: str) -> None:
    fields = [
        "alpha",
        "n_keys",
        "ch_hit_obs",
        "ch_hit_th",
        "ch_miss_obs",
        "ch_miss_th",
        "lp_hit_obs",
        "lp_hit_th",
        "lp_miss_obs",
        "lp_miss_th",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            out = {}
            for k in fields:
                v = r[k]
                out[k] = f"{v:.3f}" if isinstance(v, float) and k != "alpha" else v
            w.writerow(out)


def _polyline(points: list, color: str, width: float = 2.4, dash: str = "") -> str:
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline fill="none" stroke="{color}" stroke-width="{width}"{dash_attr} points="{pts}"/>'


def _draw_panel(
    rows: list,
    ox: float,
    oy: float,
    pw: float,
    ph: float,
    title: str,
    ymax: float,
    yticks: list,
    ch_obs_k: str,
    ch_th_k: str,
    lp_obs_k: str,
    lp_th_k: str,
) -> str:
    el = []
    el.append(f'<rect x="{ox}" y="{oy}" width="{pw}" height="{ph}" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>')
    el.append(
        f'<text x="{ox + pw/2:.1f}" y="{oy - 10:.1f}" text-anchor="middle" '
        f'font-size="13" font-weight="700" fill="#0f172a">{title}</text>'
    )

    def sx(alpha: float) -> float:
        return ox + ((alpha - 0.1) / 0.8) * pw

    def sy(val: float) -> float:
        clamped = min(max(val, 0.0), ymax)
        return oy + ph - (clamped / ymax) * ph

    # Y grid & labels
    for yt in yticks:
        y = sy(yt)
        el.append(f'<line x1="{ox}" y1="{y:.1f}" x2="{ox + pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        el.append(f'<text x="{ox - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="10.5" fill="#475569">{yt}</text>')

    # X grid & labels
    for r in rows:
        x = sx(r["alpha"])
        el.append(f'<line x1="{x:.1f}" y1="{oy}" x2="{x:.1f}" y2="{oy + ph}" stroke="#f1f5f9" stroke-width="1"/>')
        el.append(f'<text x="{x:.1f}" y="{oy + ph + 16:.1f}" text-anchor="middle" font-size="10.5" fill="#475569">{r["alpha"]:.1f}</text>')

    el.append(f'<text x="{ox + pw/2:.1f}" y="{oy + ph + 34:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">적재율 (α = N / M)</text>')

    # Curves
    ch_th_pts = [(sx(r["alpha"]), sy(r[ch_th_k])) for r in rows]
    ch_obs_pts = [(sx(r["alpha"]), sy(r[ch_obs_k])) for r in rows]
    lp_th_pts = [(sx(r["alpha"]), sy(r[lp_th_k])) for r in rows]
    lp_obs_pts = [(sx(r["alpha"]), sy(r[lp_obs_k])) for r in rows]

    el.append(_polyline(ch_th_pts, "#0e7490", width=1.6, dash="5,4"))
    el.append(_polyline(lp_th_pts, "#dc2626", width=1.6, dash="5,4"))
    el.append(_polyline(ch_obs_pts, "#0e7490", width=2.5))
    el.append(_polyline(lp_obs_pts, "#dc2626", width=2.5))

    for x, y in ch_obs_pts:
        el.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="#0e7490"/>')
    for x, y in lp_obs_pts:
        el.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="#dc2626"/>')

    # Annotate alpha=0.9 points
    r9 = rows[-1]
    el.append(
        f'<text x="{sx(0.9) - 6:.1f}" y="{sy(r9[lp_obs_k]) - 7:.1f}" text-anchor="end" '
        f'font-size="10.5" font-weight="700" fill="#b91c1c">{r9[lp_obs_k]:.2f}</text>'
    )
    el.append(
        f'<text x="{sx(0.9) - 6:.1f}" y="{sy(r9[ch_obs_k]) - 7:.1f}" text-anchor="end" '
        f'font-size="10.5" font-weight="700" fill="#0e7490">{r9[ch_obs_k]:.2f}</text>'
    )
    return "\n  ".join(el)


def save_svg(rows: list, path: str) -> None:
    W, H = 880, 360
    left_panel = _draw_panel(
        rows, 62, 54, 345, 224,
        "성공 탐색 평균 비교 횟수 (Hit)",
        ymax=6.5, yticks=[0, 1, 2, 3, 4, 5, 6],
        ch_obs_k="ch_hit_obs", ch_th_k="ch_hit_th",
        lp_obs_k="lp_hit_obs", lp_th_k="lp_hit_th",
    )
    right_panel = _draw_panel(
        rows, 498, 54, 345, 224,
        "실패 탐색 평균 비교 횟수 (Miss)",
        ymax=60.0, yticks=[0, 10, 20, 30, 40, 50, 60],
        ch_obs_k="ch_miss_obs", ch_th_k="ch_miss_th",
        lp_obs_k="lp_miss_obs", lp_th_k="lp_miss_th",
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <style>text {{ font-family: "Malgun Gothic", "Pretendard", sans-serif; }}</style>
  <rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>
  <text x="{W/2:.0f}" y="24" text-anchor="middle" font-size="14.5" font-weight="800" fill="#0f172a">
    개별 체이닝 vs 선형 탐지 적재율(α)별 탐지 횟수 비교 (M={TABLE_SIZE}, {TRIALS}회 평균)
  </text>
  <text x="18" y="170" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155" transform="rotate(-90 18 170)">평균 탐지(비교) 횟수</text>
  {left_panel}
  {right_panel}
  <!-- Legend -->
  <g transform="translate(150, 332)">
    <line x1="0" y1="0" x2="22" y2="0" stroke="#0e7490" stroke-width="2.6"/>
    <circle cx="11" cy="0" r="3" fill="#0e7490"/>
    <text x="28" y="4" font-size="11" fill="#0f172a">개별 체이닝 (실측)</text>

    <line x1="145" y1="0" x2="167" y2="0" stroke="#0e7490" stroke-width="1.6" stroke-dasharray="5,4"/>
    <text x="173" y="4" font-size="11" fill="#475569">체이닝 이론 (1+α/2, α)</text>

    <line x1="322" y1="0" x2="344" y2="0" stroke="#dc2626" stroke-width="2.6"/>
    <circle cx="333" cy="0" r="3" fill="#dc2626"/>
    <text x="350" y="4" font-size="11" fill="#0f172a">선형 탐지 (실측)</text>

    <line x1="455" y1="0" x2="477" y2="0" stroke="#dc2626" stroke-width="1.6" stroke-dasharray="5,4"/>
    <text x="483" y="4" font-size="11" fill="#475569">선형 탐지 이론 (Knuth)</text>
  </g>
</svg>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


def main() -> None:
    out_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(out_dir, "results.csv")
    svg_path = os.path.join(out_dir, "comparison.svg")

    rows = run_experiment()
    save_csv(rows, csv_path)
    save_svg(rows, svg_path)

    print(f"M={TABLE_SIZE}, trials={TRIALS}, miss_queries={MISS_QUERIES}")
    print(f"{'alpha':>5} | {'ChHit(Obs/Th)':>14} | {'ChMiss(Obs/Th)':>14} | {'LpHit(Obs/Th)':>14} | {'LpMiss(Obs/Th)':>16}")
    print("-" * 76)
    for r in rows:
        print(
            f"{r['alpha']:>5.1f} | "
            f"{r['ch_hit_obs']:>6.2f}/{r['ch_hit_th']:<6.2f} | "
            f"{r['ch_miss_obs']:>6.2f}/{r['ch_miss_th']:<6.2f} | "
            f"{r['lp_hit_obs']:>6.2f}/{r['lp_hit_th']:<6.2f} | "
            f"{r['lp_miss_obs']:>7.2f}/{r['lp_miss_th']:<7.2f}"
        )
    print(f"\nSaved: {csv_path}")
    print(f"Saved: {svg_path}")


if __name__ == "__main__":
    main()

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
from experiments.probe_experiment import _make_keys, _polyline, TRIALS, MISS_QUERIES
from src.hash_table import HashTable

M = 4093
ALPHAS = [0.25, 0.5, 1, 2, 4]

rows = []
for i, a in enumerate(ALPHAS):
    n = int(M * a)
    hit = miss = 0.0
    for t in range(TRIALS):
        rng = random.Random(4093 + i * 100 + t)
        keys = _make_keys(rng, n, "hit")
        absent = _make_keys(rng, MISS_QUERIES, "miss")
        ch = HashTable(capacity=M, auto_resize=False)
        for k in keys:
            ch.put(k, 1)
        hit += sum(ch.get_with_probes(k)[2] for k in keys) / n
        miss += sum(ch.get_with_probes(k)[2] for k in absent) / MISS_QUERIES
    real = n / M
    rows.append([a, n, round(hit / TRIALS, 3), round(1 + real / 2, 3), round(miss / TRIALS, 3), round(real, 3)])
    print(rows[-1])

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_4093.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["alpha", "n_keys", "ch_hit_obs", "ch_hit_th", "ch_miss_obs", "ch_miss_th"])
    w.writerows(rows)


def save_svg(rows, path):
    W, H = 640, 380
    ox, oy, pw, ph = 70, 50, 530, 250
    sx = lambda a: ox + a / 4 * pw
    sy = lambda v: oy + ph - v / 4.5 * ph
    el = [f'<rect x="{ox}" y="{oy}" width="{pw}" height="{ph}" fill="#ffffff" stroke="#cbd5e1"/>']
    for yt in range(5):
        el.append(f'<line x1="{ox}" y1="{sy(yt):.1f}" x2="{ox + pw}" y2="{sy(yt):.1f}" stroke="#e2e8f0"/>')
        el.append(f'<text x="{ox - 8}" y="{sy(yt) + 4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yt}</text>')
    for r in rows:
        x = sx(r[0])
        el.append(f'<line x1="{x:.1f}" y1="{oy}" x2="{x:.1f}" y2="{oy + ph}" stroke="#f1f5f9"/>')
        el.append(f'<text x="{x:.1f}" y="{oy + ph + 17}" text-anchor="middle" font-size="11" fill="#475569">{r[0]}</text>')
    for obs, th, color in ((2, 3, "#0e7490"), (4, 5, "#7c3aed")):
        el.append(_polyline([(sx(r[0]), sy(r[th])) for r in rows], color, width=1.6, dash="5,4"))
        el.append(_polyline([(sx(r[0]), sy(r[obs])) for r in rows], color, width=2.5))
        el += [f'<circle cx="{sx(r[0]):.1f}" cy="{sy(r[obs]):.1f}" r="3.4" fill="{color}"/>' for r in rows]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <style>text {{ font-family: "Malgun Gothic", "Pretendard", sans-serif; }}</style>
  <rect x="0" y="0" width="{W}" height="{H}" fill="#f8fafc"/>
  <text x="{W / 2:.0f}" y="28" text-anchor="middle" font-size="14" font-weight="800" fill="#0f172a">개별 체이닝 적재율(α)별 평균 비교 횟수 (M={M}, {TRIALS}회 평균)</text>
  <text x="20" y="{oy + ph / 2:.0f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155" transform="rotate(-90 20 {oy + ph / 2:.0f})">평균 비교 횟수</text>
  <text x="{ox + pw / 2:.0f}" y="{oy + ph + 36}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">적재율 (α = N / M)</text>
  {chr(10).join(el)}
  <g transform="translate(95, 362)" font-size="11">
    <line x1="0" y1="0" x2="22" y2="0" stroke="#0e7490" stroke-width="2.6"/><text x="28" y="4">성공 탐색 (실측)</text>
    <line x1="125" y1="0" x2="147" y2="0" stroke="#0e7490" stroke-width="1.6" stroke-dasharray="5,4"/><text x="153" y="4" fill="#475569">이론 1+α/2</text>
    <line x1="245" y1="0" x2="267" y2="0" stroke="#7c3aed" stroke-width="2.6"/><text x="273" y="4">실패 탐색 (실측)</text>
    <line x1="370" y1="0" x2="392" y2="0" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="5,4"/><text x="398" y="4" fill="#475569">이론 α</text>
  </g>
</svg>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


save_svg(rows, os.path.join(os.path.dirname(out), "comparison_4093.svg"))

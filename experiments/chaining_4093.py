import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
from experiments.probe_experiment import _make_keys, TRIALS, MISS_QUERIES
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

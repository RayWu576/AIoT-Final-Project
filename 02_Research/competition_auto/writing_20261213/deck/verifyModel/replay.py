"""Pure Python, no board or third-party dependencies. Only the eight sample 224 paths."""
import argparse
import csv
import hashlib
import io
import json
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
meta = json.loads((HERE / "provenance.json").read_bytes())
blob = (HERE / "weights.json").read_bytes()
if hashlib.sha256(blob).hexdigest() != meta["weights_sha256"]:
    raise ValueError("weights.json checksum mismatch")
params = json.loads(blob)
grid = params["greens"]  # Preserve the original tie order, not ascending seconds.
seen = set()


def cart(x):
    i = 0
    while True:
        seen.add(i)
        n = params["CART_nodes"][str(i)]
        if n["feature"] == 255:
            return n["prediction"]
        i = n["left" if x[n["feature"]] <= n["threshold"] else "right"]


def linear(x, w, b):
    y = [0.] * len(b)
    for xi, row in zip(x, w):
        for j, weight in enumerate(row):
            y[j] += xi * weight
    return [v + bias for v, bias in zip(y, b)]


def q_values(x, weights):
    z = [v / (16. if j < 2 else 15.) for j, v in enumerate(x)]
    for i in (0, 2):
        z = [max(v, 0.) for v in linear(z, weights[i], weights[i + 1])]
    return linear(z, weights[4], weights[5])


def score(x):
    # Only the local branch is exercised here. Reject unexpected inputs.
    d = [x[i] - x[i + 1] for i in (2, 4, 6)]
    same = d[0] * d[1] > 0
    persistent = same and d[0] * d[2] > 0 and abs(sum(d)) >= 24
    guard = max(x[:2]) >= 10 or (same and max(sum(x[2::2]), sum(x[3::2])) >= 39)
    if persistent or guard:
        raise ValueError("Not a sample 224 local-ensemble path")
    b = cart(x)
    qs = [q_values(x, m) for m in params["weights"]]
    valid = [j for j, g in enumerate(grid) if abs(g - grid[b]) <= 2]
    a = max(valid, key=lambda j: qs[0][j] + qs[1][j] + qs[2][j])
    gains = [q[a] - q[b] for q in qs]
    mean = (gains[0] + gains[1] + gains[2]) / 3.
    var = sum((v - mean) ** 2 for v in gains) / 3.
    accept = mean > 0. and mean * mean > var
    choice = grid[a if accept else b]
    return choice, [grid[b], grid[a], *[f"{v:.9f}" for v in (*gains, mean, sqrt(var))],
                    int(accept), choice]


def run():
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["bits_NS_EW", "first_axis", *[f"x{j}" for j in range(8)],
                     "tree_s", "local_best_s", *[f"gain_{s}" for s in meta["network_seeds"]],
                     "mean_gain", "population_sd", "accept_change", "first_axis_s",
                     "final_NS_s", "final_EW_s"])
    if meta["last_occupancy_mask"] != 0:
        raise ValueError("This example assumes no occupancy override")
    for bits, expected in meta["ns_seconds_by_code"].items():
        a, b = map(int, bits)
        x = [v + inc for v, inc in zip(meta["prefix"], [a, b, a, b, 0, 0, 0, 0])]
        swap = [x[j ^ 1] for j in range(8)]
        u, forward = score(x)
        v, reverse = score(swap)
        # Mean of NS estimates u and 24-v, rounding half seconds toward 12.
        ns = 12 + int((u - v) / 2)
        if ns != expected:
            raise ValueError(f"{bits}: expected {expected}, got {ns}")
        writer.writerow([bits, "NS", *x, *forward, ns, 24 - ns])
        writer.writerow([bits, "EW", *swap, *reverse, ns, 24 - ns])
        print(f"{bits}  NS={ns:2d} s   EW={24 - ns:2d} s")
    if len(seen) != meta["cart_retained_nodes"]:
        raise ValueError("The retained tree paths changed")
    return out.getvalue()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="Regenerate sample224.csv")
    args = ap.parse_args()
    dest = HERE / "sample224.csv"
    result = run()
    if args.write:
        with dest.open("w", encoding="utf-8", newline="") as f:
            f.write(result)
    if dest.read_text(encoding="utf-8") != result:
        raise ValueError("sample224.csv differs from the replay")
    print("PASS: four bit patterns, both orientations, three Q gains per path")


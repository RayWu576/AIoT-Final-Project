"""Paired history DDQN with the original hyperparameters and a variable action head.

Run from competition_auto: python -B -m timing_sensitivity.train_grid
No board I/O. Checkpoints are private to this study.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

from dqn_lab import paired
from dqn_lab.train import GAMMA, SEEDS, forward, np

HERE = Path(__file__).resolve().parent
GRIDS = {4: (12, 16, 8), 2: (12, 16, 8, 14, 10),
         1: (12, 16, 8, 14, 10, 13, 11, 15, 9)}
MODELS = HERE / "models"


def advance(queues, arrivals, ns_green):
    """One 30-second cycle, 2s yellow and 1s all-red after either green."""
    queues = queues.copy()
    area = np.zeros(len(queues), dtype=np.int64)
    for second in range(30):
        queues += arrivals[:, second]
        queues[:, 0] -= (queues[:, 0] > 0) & (second < ns_green)
        queues[:, 1] -= (queues[:, 1] > 0) & (second >= ns_green + 3) & (second < 27)
        area += queues.sum(axis=1)
    return queues, area


def fit(seed, greens):
    dim = 8
    env, batch, blocks = paired.ENV, paired.BATCH, paired.BLOCKS
    actions = len(greens)
    traffic = np.random.default_rng(seed + 40000)
    rng = np.random.default_rng(seed)
    params = []
    for ins, outs in ((dim, 32), (32, 16), (16, actions)):
        params.extend([rng.normal(0, (2 / ins)**.5, (ins, outs)), np.zeros(outs)])
    target = [value.copy() for value in params]
    moment = [np.zeros_like(value) for value in params]
    variance = [value.copy() for value in moment]
    states = np.empty((paired.CAP, dim))
    successors = np.empty((paired.CAP, actions, dim))
    rewards = np.empty((paired.CAP, actions))
    discounts = np.empty((paired.CAP, 1))
    decisions = updates = 0
    history = []
    rates = np.empty((env, 20, 2))
    rates[::4] = (.3, .3)
    rates[1::4, :10] = (.48, .12)
    rates[1::4, 10:] = (.12, .48)
    rates[2::4] = (.1, .35)
    rates[2::4, ::4] = (.7, .1)
    rates[3::4] = (.65, .65)
    branch_greens = np.tile(greens, env)
    for block in range(blocks):
        arrivals = traffic.random((env, 20, 30, 2)) < rates[:, :, None, :]
        counts = arrivals.sum(axis=2)
        queues, _ = advance(np.zeros((env, 2), dtype=np.int64), arrivals[:, 0], 12)
        epsilon = max(.05, 1 - .95 * block / (blocks * .8))
        area_total = 0
        for t in range(1, 20):
            x = paired.observe(queues, counts, t - 1, dim)
            action = np.where(rng.random(env) < epsilon, rng.integers(actions, size=env),
                              forward(params, x)[2].argmax(1))
            after, area = advance(np.repeat(queues, actions, 0), np.repeat(arrivals[:, t], actions, 0),
                                  branch_greens)
            branches = after.reshape(env, actions, 2)
            slots = (np.arange(env) + decisions) % paired.CAP
            states[slots] = x
            for candidate in range(actions):
                successors[slots, candidate] = paired.observe(branches[:, candidate], counts, t, dim)
            rewards[slots] = -area.reshape(env, actions) / 600
            discounts[slots] = GAMMA if t < 19 else 0
            queues = branches[np.arange(env), action]
            area_total += int(area.reshape(env, actions)[np.arange(env), action].sum())
            decisions += env
            if decisions < 1024:
                continue
            for _ in range(2):
                updates += 1
                ids = rng.integers(min(decisions, paired.CAP), size=batch)
                past = states[ids]
                nxt = successors[ids].reshape(-1, dim)
                greedy = forward(params, nxt)[2].argmax(1)
                future = forward(target, nxt)[2][np.arange(len(greedy)), greedy].reshape(batch, actions)
                goal = rewards[ids] + discounts[ids] * future
                a, b, estimate = forward(params, past)
                err = estimate - goal
                relative = np.clip(err - err.mean(1, keepdims=True), -1, 1)
                d = (np.clip(err, -1, 1) + 2 * (relative - relative.mean(1, keepdims=True))) / (actions * batch)
                db = (d @ params[4].T) * (b > 0)
                da = (db @ params[2].T) * (a > 0)
                grads = [past.T @ da, da.sum(0), a.T @ db, db.sum(0), b.T @ d, d.sum(0)]
                for j, grad in enumerate(grads):
                    moment[j] = .9 * moment[j] + .1 * grad
                    variance[j] = .999 * variance[j] + .001 * grad * grad
                    params[j] -= .001 * (moment[j] / (1 - .9**updates)) / (
                        np.sqrt(variance[j] / (1 - .999**updates)) + 1e-8)
                if updates % 100 == 0:
                    target = [value.copy() for value in params]
        history.append([block + 1, epsilon, area_total / env])
    if not all(np.isfinite(value).all() for value in params):
        raise ValueError("nonfinite trained weights")
    return params, dict(seed=seed, traffic_seed=seed + 40000, decisions=decisions,
                        simulated_branches=actions * decisions, updates=updates, history=history)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, nargs="+", choices=GRIDS, default=[2, 1])
    args = parser.parse_args()
    MODELS.mkdir(exist_ok=True)
    for step in args.steps:
        for seed in SEEDS:
            dest = MODELS / f"step{step}_{seed}.npz"
            meta = dest.with_suffix(".json")
            if meta.exists() and dest.exists():
                record = json.loads(meta.read_text())
                if record["weight_sha256"] == paired.sha(dest) and record["trainer"] == paired.sha(Path(__file__)):
                    continue
            print(f"Starting {step=} {seed=}", flush=True)
            start = datetime.now(timezone.utc).isoformat()
            params, info = fit(seed, GRIDS[step])
            # Optional validation run can reproduce the archived coarse model.
            if step == 4:
                original = paired.FOLDER / f"history_{seed}.npz"
                with np.load(original) as weights:
                    assert all(np.allclose(p, weights[f"arr_{i}"], rtol=1e-10, atol=1e-10)
                               for i, p in enumerate(params))
            np.savez(dest, *params)
            info.update(start=start, end=datetime.now(timezone.utc).isoformat(), greens=GRIDS[step],
                        weight_sha256=paired.sha(dest), trainer=paired.sha(Path(__file__)))
            meta.write_text(json.dumps(info, indent=1))
            print(f"Done {step=} {seed=} updates={info['updates']}", flush=True)


if __name__ == "__main__":
    main()

"""Relabel the original CART training observations for a grid of green times.

The first action is the balanced split, and ties use the order supplied by the
caller. The original training rollouts are fixed across all grids.
"""
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[2] / "project" / "embedded" / "model"
sys.path.insert(0, str(MODEL_DIR))
import train_model as original

LIMITS = original.LIMITS
COARSE = (12, 16, 8)


def _validate(greens):
    if (not greens or greens[0] != 12 or len(set(greens)) != len(greens)
            or any(not isinstance(g, (int, np.integer)) or not 8 <= g <= 16 for g in greens)):
        raise ValueError("Use unique integer NS green lengths 8..16 with balanced first")


@lru_cache(maxsize=1)
def training_states():
    random_states = original.sample_states(original.TRAIN_SEED, 80000)
    rollout_states, _ = original.rollout_training_states()
    states = np.concatenate((random_states, rollout_states))
    states.flags.writeable = False
    return states


def teacher_costs(greens, states):
    """Thirty times the one-cycle forecast queue area, evaluated exactly."""
    q0, q1, a0, a1 = np.asarray(states, dtype=np.int64)[:, :4].T
    costs = np.empty((len(q0), len(greens)), dtype=np.int64)
    for action, green in enumerate(greens):
        ns, ew = 30 * q0, 30 * q1
        area = np.zeros_like(ns)
        for second in range(30):
            ns += a0
            ew += a1
            if second < green:
                np.maximum(0, ns - 30, out=ns)
            elif green + 3 <= second < 27:
                np.maximum(0, ew - 30, out=ew)
            area += ns + ew
        costs[:, action] = area
    return costs


def _fit(states, labels, classes):
    """Original integer-threshold CART split and tie rules with K classes."""
    nodes = []

    def build(indices, depth):
        counts = np.bincount(labels[indices], minlength=classes)
        node = dict(feature=255, threshold=0, left=0, right=0, prediction=int(counts.argmax()))
        node_id = len(nodes)
        nodes.append(node)
        if (depth >= original.TREE_MAX_DEPTH or len(indices) < 2 * original.TREE_MIN_LEAF
                or counts.max() == len(indices)):
            return node_id

        parent_impurity = len(indices) - float(counts @ counts) / len(indices)
        best_gain, best_feature, best_threshold = 1e-12, None, None
        for feature, limit in enumerate(LIMITS):
            bins = states[indices, feature] * classes + labels[indices]
            hist = np.bincount(bins, minlength=(limit + 1) * classes).reshape(-1, classes)
            left = np.cumsum(hist, axis=0)[:-1]
            right = counts - left
            nleft, nright = left.sum(axis=1), right.sum(axis=1)
            ok = (nleft >= original.TREE_MIN_LEAF) & (nright >= original.TREE_MIN_LEAF)
            impurity = np.full(limit, np.inf)
            impurity[ok] = (len(indices) - (left[ok] ** 2).sum(axis=1) / nleft[ok]
                            - (right[ok] ** 2).sum(axis=1) / nright[ok])
            threshold = int(impurity.argmin())
            gain = parent_impurity - impurity[threshold]
            if gain > best_gain:
                best_gain, best_feature, best_threshold = gain, feature, threshold
        if best_feature is not None:
            goes_left = states[indices, best_feature] <= best_threshold
            node.update(feature=best_feature, threshold=best_threshold,
                        left=build(indices[goes_left], depth + 1),
                        right=build(indices[~goes_left], depth + 1))
        return node_id

    build(np.arange(len(states)), 0)
    return nodes


def train_grid(greens):
    greens = tuple(greens)
    _validate(greens)
    states = training_states()
    labels = teacher_costs(greens, states).argmin(axis=1)
    nodes = _fit(states, labels, len(greens))
    if greens == COARSE:
        archived = json.loads((MODEL_DIR / "model_tree.json").read_bytes())
        digest = hashlib.sha256(json.dumps(nodes, sort_keys=True, separators=(",", ":")).encode())
        if digest.hexdigest() != archived["model_sha256"] or nodes != archived["nodes"]:
            raise AssertionError("Re-fitted coarse tree differs from the archived tree")
    return nodes


@lru_cache(maxsize=65536)
def _fallback(greens, state):
    # Host hybrid baseline uses the fluid rule when queues exceed the CART domain.
    best_cost = None
    best_action = 0
    for action, green in enumerate(greens):
        ns, ew, area = state[0] * 30, state[1] * 30, 0
        for second in range(30):
            ns += state[2]
            ew += state[3]
            if second < green:
                ns = max(0, ns - 30)
            elif green + 3 <= second < 27:
                ew = max(0, ew - 30)
            area += ns + ew
        if best_cost is None or area < best_cost:
            best_cost, best_action = area, action
    return best_action


def choose_tree(nodes, greens, features):
    state = features[:4]
    if any(v < 0 or v > limit for v, limit in zip(state, LIMITS)):
        return _fallback(tuple(greens), tuple(map(int, state)))
    node = nodes[0]
    while node["feature"] != 255:
        branch = "left" if state[node["feature"]] <= node["threshold"] else "right"
        node = nodes[node[branch]]
    return node["prediction"]


def choose_many(nodes, greens, features):
    states = np.asarray(features, dtype=np.int64)[:, :4]
    in_domain = np.all((states >= 0) & (states <= LIMITS), axis=1)
    result = np.empty(len(states), dtype=np.int64)
    if np.any(in_domain):
        cols = ("feature", "threshold", "left", "right", "prediction")
        split, threshold, left, right, prediction = np.array([[n[c] for c in cols] for n in nodes]).T
        rows = np.flatnonzero(in_domain)
        indices = np.zeros(len(rows), dtype=np.int64)
        for _ in range(original.TREE_MAX_DEPTH + 1):
            open_nodes = split[indices] != 255
            if not open_nodes.any():
                break
            i = indices[open_nodes]
            go_left = states[rows[open_nodes], split[i]] <= threshold[i]
            indices[open_nodes] = np.where(go_left, left[i], right[i])
        result[rows] = prediction[indices]
    if np.any(~in_domain):
        result[~in_domain] = teacher_costs(greens, states[~in_domain]).argmin(axis=1)
    return result

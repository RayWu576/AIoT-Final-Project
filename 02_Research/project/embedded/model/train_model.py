"""Fit/export a small integer decision tree that imitates score_plans.

Requires Python + NumPy OFFLINE only. Firmware uses the generated C99 files.
No RL, online learning, API credentials, network or model downloads involved.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT))
from traffic_core import score_plans, simulate, durations
from synthetic_scenarios import SCENARIOS, SyntheticRecorder, generate_arrivals

FEATURES = ("queue_ns", "queue_ew", "arrivals_ns_30", "arrivals_ew_30")
LIMITS = (120, 120, 30, 30)
# Freeze these splits before fitting. No holdout selection/tuning is performed.
TRAIN_SEED = 20261020
TEST_SEED = 20261021
TRAIN_ROLLOUT_SEEDS = tuple(0xc0010000 + i for i in range(8))
HOLDOUT_ROLLOUT_SEEDS = (0xa5a50001, 0xa5a50002, 0xa5a50003)
TREE_MAX_DEPTH = 10
TREE_MIN_LEAF = 8


def teacher_costs(states):
    """Vectorized traffic_core.score_plans, including its six-decimal ties."""
    states = np.asarray(states, dtype=np.int64)
    result = []
    for plan in range(3):
        qns, qew = states[:, 0].astype(float), states[:, 1].astype(float)
        rns, rew = states[:, 2] / 30.0, states[:, 3] / 30.0
        area = np.zeros(len(states), dtype=float)
        for phase, seconds in enumerate(durations(plan)):
            for _ in range(seconds):
                qns, qew = qns + rns, qew + rew
                if phase == 0:
                    qns = np.maximum(0.0, qns - 1)
                elif phase == 3:
                    qew = np.maximum(0.0, qew - 1)
                area += qns + qew
        result.append(np.round(area, 6))
    return np.stack(result, axis=1)


def teacher(state):
    obs = {"queue_ns": state[0], "queue_ew": state[1],
           "arrival_rate_ns": state[2] / 30, "arrival_rate_ew": state[3] / 30}
    return score_plans(obs)[0]["plan_id"]


def domain_mask(states):
    return np.all((states >= 0) & (states <= np.array(LIMITS)), axis=1)


def sample_states(seed, count):
    rng = np.random.default_rng(seed)
    # Equal low-queue and full-domain strata avoid a saturated-queue majority
    # hiding the decision boundaries relevant to these synthetic rollouts.
    low = count // 2
    states = np.column_stack((rng.integers(0, 121, count), rng.integers(0, 121, count),
                              rng.integers(0, 31, count), rng.integers(0, 31, count)))
    states[:low, :2] = rng.integers(0, 25, (low, 2))
    return states.astype(np.int64)


def rollout_training_states():
    result = []
    for scenario in SCENARIOS:
        for seed in TRAIN_ROLLOUT_SEEDS:
            arrivals = generate_arrivals(scenario, seed)
            for policy in (teacher, lambda state: 0, lambda state: (state[0] + state[1]) % 3):
                recorder = SyntheticRecorder(policy)
                simulate(arrivals, recorder)
                result.extend(recorder.states)
    states = np.asarray(result, dtype=np.int64)
    valid = domain_mask(states)
    return states[valid], int((~valid).sum())


def fit_tree(states, labels):
    nodes = []

    def build(indices, depth):
        counts = np.bincount(labels[indices], minlength=3)
        prediction = int(np.argmax(counts))  # lowest class wins an exact tie
        node_id = len(nodes)
        nodes.append({"feature": 255, "threshold": 0, "left": 0, "right": 0,
                      "prediction": prediction})
        if depth >= TREE_MAX_DEPTH or len(indices) < 2 * TREE_MIN_LEAF or counts.max() == len(indices):
            return node_id
        parent_impurity = len(indices) - float(counts @ counts) / len(indices)
        best_gain, best_feature, best_threshold = 1e-12, None, None
        for feature, limit in enumerate(LIMITS):
            histogram = np.bincount(states[indices, feature] * 3 + labels[indices],
                                    minlength=(limit + 1) * 3).reshape(-1, 3)
            left_counts = np.cumsum(histogram, axis=0)[:-1]
            right_counts = counts - left_counts
            left_n, right_n = left_counts.sum(axis=1), right_counts.sum(axis=1)
            eligible = (left_n >= TREE_MIN_LEAF) & (right_n >= TREE_MIN_LEAF)
            impurity = np.full(limit, np.inf)
            impurity[eligible] = (len(indices)
                - (left_counts[eligible] ** 2).sum(axis=1) / left_n[eligible]
                - (right_counts[eligible] ** 2).sum(axis=1) / right_n[eligible])
            threshold = int(np.argmin(impurity))
            gain = parent_impurity - impurity[threshold]
            if gain > best_gain:
                best_gain, best_feature, best_threshold = gain, feature, threshold
        if best_feature is None:
            return node_id
        goes_left = states[indices, best_feature] <= best_threshold
        left = build(indices[goes_left], depth + 1)
        right = build(indices[~goes_left], depth + 1)
        nodes[node_id].update(feature=best_feature, threshold=best_threshold, left=left, right=right)
        return node_id

    build(np.arange(len(states)), 0)
    return nodes


def predict(nodes, state):
    # A deterministic balanced fallback is part of the exported C contract.
    if any(value < 0 or value > limit for value, limit in zip(state, LIMITS)):
        return 0
    index = 0
    while nodes[index]["feature"] != 255:
        node = nodes[index]
        index = node["left"] if state[node["feature"]] <= node["threshold"] else node["right"]
    return nodes[index]["prediction"]


def score_states(nodes, states):
    costs = teacher_costs(states)
    expected = np.argmin(costs, axis=1)
    predicted = np.array([predict(nodes, state) for state in states])
    regret = np.maximum(0, costs[np.arange(len(states)), predicted] - costs.min(axis=1))
    return {"samples": len(states), "accuracy_against_teacher": float(np.mean(expected == predicted)),
            "mean_one_cycle_regret_vehicle_seconds": float(np.mean(regret)),
            "max_one_cycle_regret_vehicle_seconds": float(regret.max()),
            "class_counts_teacher": np.bincount(expected, minlength=3).tolist(),
            "class_counts_model": np.bincount(predicted, minlength=3).tolist()}


def export_c(nodes, model_sha):
    header = '''#ifndef TA_TRAFFIC_MODEL_H
#define TA_TRAFFIC_MODEL_H

#include <stdint.h>

#define TA_MODEL_QUEUE_MAX 120u
#define TA_MODEL_ARRIVALS_30_MAX 30u
#define TA_MODEL_FEATURE_COUNT 4u
#define TA_MODEL_NODE_COUNT %du
#define TA_MODEL_MAX_DEPTH %du
#define TA_MODEL_SHA256 "%s"

/* Inputs: current queues and PAST 30-second arrival counts (not rates).
 * Returns legal plan 0/1/2; out-of-domain inputs return balanced plan 0.
 * Domain checking lets the caller report this fallback explicitly.
 * No heap, floating point, operating system, network or runtime model load. */
int ta_model_in_domain(uint32_t queue_ns, uint32_t queue_ew,
                       uint32_t arrivals_ns_30, uint32_t arrivals_ew_30);
uint32_t ta_model_predict(uint32_t queue_ns, uint32_t queue_ew,
                          uint32_t arrivals_ns_30, uint32_t arrivals_ew_30);
uint32_t ta_model_storage_bytes(void);

#endif
''' % (len(nodes), TREE_MAX_DEPTH, model_sha)
    source = '''/* Generated by train_model.py; do not edit tree data manually.
 * Supervised imitation of traffic_core.score_plans; this is not RL.
 * Integer split is feature <= threshold, feature order is queues NS/EW,
 * then historical 30-second arrival counts NS/EW. Leaf 255; tie -> low ID.
 */
#include "traffic_model.h"

typedef struct {
    uint16_t left;
    uint16_t right;
    uint8_t feature;
    uint8_t threshold;
    uint8_t prediction;
} ta_node_t;

static const ta_node_t ta_nodes[TA_MODEL_NODE_COUNT] = {
'''
    for node in nodes:
        source += "    {%du, %du, %du, %du, %du},\n" % (node["left"], node["right"], node["feature"], node["threshold"], node["prediction"])
    source += '''};

int ta_model_in_domain(uint32_t queue_ns, uint32_t queue_ew,
                       uint32_t arrivals_ns_30, uint32_t arrivals_ew_30)
{
    return queue_ns <= TA_MODEL_QUEUE_MAX && queue_ew <= TA_MODEL_QUEUE_MAX
        && arrivals_ns_30 <= TA_MODEL_ARRIVALS_30_MAX
        && arrivals_ew_30 <= TA_MODEL_ARRIVALS_30_MAX;
}

uint32_t ta_model_predict(uint32_t queue_ns, uint32_t queue_ew,
                          uint32_t arrivals_ns_30, uint32_t arrivals_ew_30)
{
    const uint32_t features[TA_MODEL_FEATURE_COUNT] = {
        queue_ns, queue_ew, arrivals_ns_30, arrivals_ew_30
    };
    uint16_t index = 0u;
    if (!ta_model_in_domain(queue_ns, queue_ew, arrivals_ns_30, arrivals_ew_30)) {
        return 0u;
    }
    while (ta_nodes[index].feature != 255u) {
        const ta_node_t *node = &ta_nodes[index];
        index = features[node->feature] <= node->threshold ? node->left : node->right;
    }
    return (uint32_t)ta_nodes[index].prediction;
}

uint32_t ta_model_storage_bytes(void)
{
    return (uint32_t)sizeof(ta_nodes);
}
'''
    (HERE / "traffic_model.h").write_text(header, encoding="utf-8")
    (HERE / "traffic_model.c").write_text(source, encoding="utf-8")


def temporal_validation(nodes):
    results = []
    heldout_states = []
    for scenario in SCENARIOS:
        for seed in HOLDOUT_ROLLOUT_SEEDS:
            arrivals = generate_arrivals(scenario, seed)
            fixed, _, _ = simulate(arrivals)
            rule_agent = SyntheticRecorder(teacher, "reference_rules")
            rules, _, _ = simulate(arrivals, rule_agent)
            model_agent = SyntheticRecorder(lambda state: predict(nodes, state), "tiny_tree")
            model, _, _ = simulate(arrivals, model_agent)
            heldout_states.extend(model_agent.states)
            out_of_domain = sum(any(v > lim for v, lim in zip(state, LIMITS)) for state in model_agent.states)
            results.append({"scenario": scenario, "seed": seed, "seconds": len(arrivals),
                            "fixed_balanced": fixed, "reference_rules": rules, "tiny_tree": model,
                            "model_out_of_domain_decisions": out_of_domain,
                            "model_queue_area_change_vs_fixed_percent": 100 * (model["queue_vehicle_seconds"] / fixed["queue_vehicle_seconds"] - 1),
                            "model_queue_area_change_vs_rules_percent": 100 * (model["queue_vehicle_seconds"] / rules["queue_vehicle_seconds"] - 1)})
    states = np.array(heldout_states, dtype=np.int64)
    valid = domain_mask(states)
    return results, states[valid], int((~valid).sum())


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-samples", type=int, default=80000)
    parser.add_argument("--test-samples", type=int, default=20000)
    args = parser.parse_args()
    training = sample_states(TRAIN_SEED, args.train_samples)
    rollout_states, training_ood = rollout_training_states()
    training = np.concatenate((training, rollout_states))
    # Reserve test states now; reject duplicate train states to prevent leakage.
    test_raw = sample_states(TEST_SEED, args.test_samples)
    train_set = set(map(tuple, training.tolist()))
    test = np.array([state for state in test_raw.tolist() if tuple(state) not in train_set], dtype=np.int64)
    # Validate the vectorized oracle against the unmodified reference routine.
    oracle_costs = teacher_costs(training)
    for state, costs in zip(training[::251], oracle_costs[::251]):
        obs = {"queue_ns": int(state[0]), "queue_ew": int(state[1]),
               "arrival_rate_ns": int(state[2]) / 30, "arrival_rate_ew": int(state[3]) / 30}
        reference = score_plans(obs)
        by_plan = {row["plan_id"]: row["predicted_queue_vehicle_seconds"] for row in reference}
        if any(abs(float(costs[p]) - by_plan[p]) > 1e-6 for p in range(3)):
            raise AssertionError("vector oracle differs from traffic_core.score_plans")
    labels = np.argmin(oracle_costs, axis=1)
    nodes = fit_tree(training, labels)
    canonical = json.dumps(nodes, sort_keys=True, separators=(",", ":")).encode("utf-8")
    model_sha = hashlib.sha256(canonical).hexdigest()
    tree = {"format": "ta_integer_tree_v1", "features": FEATURES, "limits_inclusive": LIMITS,
            "model_sha256": model_sha, "max_depth": TREE_MAX_DEPTH, "nodes": nodes}
    (HERE / "model_tree.json").write_text(json.dumps(tree, indent=2) + "\n", encoding="utf-8")
    export_c(nodes, model_sha)
    scenarios, temporal_states, temporal_ood = temporal_validation(nodes)
    # Trajectories are held out by seed. Shared possible states are reported,
    # not claimed to be disjoint state-space samples.
    temporal_overlap = sum(tuple(state) in train_set for state in temporal_states.tolist())
    metrics = {"kind": "synthetic_policy_distillation", "is_real_traffic_evidence": False,
        "teacher": "unmodified traffic_core.score_plans one-cycle fluid lookahead",
        "training_seed": TRAIN_SEED, "test_seed": TEST_SEED,
        "training_rollout_seeds": TRAIN_ROLLOUT_SEEDS, "heldout_rollout_seeds": HOLDOUT_ROLLOUT_SEEDS,
        "training_samples": len(training), "training_rollout_samples": len(rollout_states),
        "training_rollout_out_of_domain_removed": training_ood,
        "test_duplicate_training_states_removed": len(test_raw) - len(test),
        "tree_nodes": len(nodes), "tree_max_depth": TREE_MAX_DEPTH,
        "tree_min_leaf": TREE_MIN_LEAF,
        "tree_typical_c_storage_bytes": 8 * len(nodes), "tree_worst_case_decision_comparisons": TREE_MAX_DEPTH,
        "model_sha256": model_sha, "training": score_states(nodes, training),
        "heldout_states": score_states(nodes, test),
        "heldout_temporal_in_domain_states": score_states(nodes, temporal_states),
        "heldout_temporal_states_also_in_training": temporal_overlap,
        "heldout_temporal_out_of_domain_decisions": temporal_ood,
        "scenarios": scenarios,
        "limitations": ["Artificial arrivals, single intersection, one vehicle per green second.",
            "Tree imitates a hand-designed cost oracle; not reinforcement learning or proof of superiority.",
            "Only queues <=120 and past 30-second counts <=30 are in training domain.",
            "Outside domain, deployed predictor returns balanced plan 0; report fallback.",
            "On-board latency, bitstream, SD boot and real sensors require physical-board validation."]}
    (HERE / "validation.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    with (HERE / "model_test_vectors.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow((*FEATURES, "plan_id"))
        for state in test[:2000]:
            writer.writerow((*map(int, state), predict(nodes, state)))
        for state in ((0, 0, 0, 0), (120, 120, 30, 30), (121, 0, 0, 0),
                      (0, 121, 0, 0), (0, 0, 31, 0), (0, 0, 0, 31), (0xffffffff, 0, 0, 0)):
            writer.writerow((*state, predict(nodes, state)))
    with (HERE / "synthetic_test_vectors.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(("scenario_id", "seed", "second", "ns_arrivals", "ew_arrivals"))
        for scenario_id, scenario in enumerate(SCENARIOS):
            seed = HOLDOUT_ROLLOUT_SEEDS[0]
            for second, arrivals in enumerate(generate_arrivals(scenario, seed)):
                writer.writerow((scenario_id, seed, second, *arrivals))
    print(json.dumps({key: metrics[key] for key in ("training_samples", "tree_nodes", "tree_typical_c_storage_bytes", "heldout_states", "heldout_temporal_in_domain_states", "heldout_temporal_out_of_domain_decisions")}, indent=2))


if __name__ == "__main__":
    run()

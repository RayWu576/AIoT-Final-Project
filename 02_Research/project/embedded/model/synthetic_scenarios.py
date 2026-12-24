"""Deterministic synthetic Bernoulli arrivals shared with the board fixture.

One possible arrival per direction per second. Inputs are generated demand,
not measurements or a calibrated road model. No lookahead enters a policy.
"""
from dataclasses import dataclass

SCENARIOS = ("balanced", "ns_heavy", "ew_heavy", "direction_switch", "bursty", "overload")
SECONDS = 600
MASK32 = 0xffffffff


def xorshift32(state):
    state ^= (state << 13) & MASK32
    state ^= state >> 17
    state ^= (state << 5) & MASK32
    return state & MASK32


def rates_per_thousand(scenario, second):
    if scenario == "balanced":
        return 300, 300
    if scenario == "ns_heavy":
        return 460, 160
    if scenario == "ew_heavy":
        return 160, 460
    if scenario == "direction_switch":
        return (480, 120) if second < 300 else (120, 480)
    if scenario == "bursty":
        return (700, 100) if second % 120 < 30 else (100, 350)
    if scenario == "overload":
        return 650, 650
    raise ValueError("unknown synthetic scenario")


def generate_arrivals(scenario, seed, seconds=SECONDS):
    ns_state = int(seed) & MASK32 or 1
    ew_state = (int(seed) ^ 0x9e3779b9) & MASK32 or 1
    arrivals = []
    for second in range(seconds):
        ns_state, ew_state = xorshift32(ns_state), xorshift32(ew_state)
        ns_rate, ew_rate = rates_per_thousand(scenario, second)
        arrivals.append((int(ns_state % 1000 < ns_rate), int(ew_state % 1000 < ew_rate)))
    return arrivals


@dataclass
class SyntheticRecorder:
    """Adapter captures only past observations emitted by traffic_core.simulate."""
    policy: object
    backend: str = "capture"

    def __post_init__(self):
        self.states = []

    def select(self, observation):
        state = (int(observation["queue_ns"]), int(observation["queue_ew"]),
                 int(round(30 * observation["arrival_rate_ns"])),
                 int(round(30 * observation["arrival_rate_ew"])))
        self.states.append(state)
        return {"plan_id": self.policy(state), "reason": "synthetic policy"}

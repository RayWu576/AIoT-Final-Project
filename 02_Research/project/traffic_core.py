"""Small, deterministic traffic prototype. Units: vehicles and seconds.

This FIFO queue model is synthetic; it is not SUMO or a real road simulator.
The cycle/phase contract matches the FPGA traffic_fsm module.
"""
from collections import deque
from dataclasses import dataclass
import csv
import math

PLANS = {0: (12, 12), 1: (16, 8), 2: (8, 16)}
PHASES = ("NS_GREEN", "NS_YELLOW", "ALL_RED_NS", "EW_GREEN", "EW_YELLOW", "ALL_RED_EW")
CYCLE_SECONDS = 30


def check_plan(value):
    if type(value) is not int or value not in PLANS:
        raise ValueError("plan_id must be integer 0, 1, or 2")
    return value


def durations(plan):
    ns, ew = PLANS[check_plan(plan)]
    return (ns, 2, 1, ew, 2, 1)


@dataclass
class Controller:
    phase: int = 0
    remaining: int = 12
    active_plan: int = 0
    pending_plan: int = 0
    cycle_count: int = 0

    def submit(self, plan):
        self.pending_plan = check_plan(plan)

    def tick(self):
        """Advance one second. A new plan is latched only at phase 5 -> 0."""
        if self.remaining > 1:
            self.remaining -= 1
        else:
            self.phase = (self.phase + 1) % 6
            if self.phase == 0:
                self.active_plan = self.pending_plan
                self.cycle_count += 1
            self.remaining = durations(self.active_plan)[self.phase]

    def status(self):
        return {"phase": self.phase, "phase_name": PHASES[self.phase],
                "remaining": self.remaining, "active_plan": self.active_plan,
                "pending_plan": self.pending_plan, "cycle_count": self.cycle_count,
                "display_enabled": self.phase in (0, 3)}


def load_arrivals(path):
    """CSV: second,ns_arrivals,ew_arrivals; consecutive seconds starting at 0."""
    result = []
    with open(path, newline="", encoding="utf-8") as f:
        for expected, row in enumerate(csv.DictReader(f)):
            second = int(row["second"])
            ns, ew = int(row["ns_arrivals"]), int(row["ew_arrivals"])
            if second != expected or min(ns, ew) < 0:
                raise ValueError("CSV seconds must be consecutive; arrivals must be nonnegative")
            result.append((ns, ew))
    if not result:
        raise ValueError("CSV has no arrivals")
    return result


def validate_observation(data):
    clean = {}
    for key in ("queue_ns", "queue_ew", "arrival_rate_ns", "arrival_rate_ew"):
        value = data[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{key} must be a number")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{key} must be finite and nonnegative")
        clean[key] = float(value)
    return clean


def score_plans(observation):
    """One-cycle fluid lookahead from CURRENT queues and PAST observed rates.

    Score is predicted queue vehicle-seconds, not a guaranteed road benefit.
    NS is served first in every plan; service capacity is 1 vehicle/green second.
    """
    obs = validate_observation(observation)
    scores = []
    for plan in PLANS:
        q_ns, q_ew = obs["queue_ns"], obs["queue_ew"]
        area = 0.0
        for phase, seconds in enumerate(durations(plan)):
            for _ in range(seconds):
                q_ns += obs["arrival_rate_ns"]
                q_ew += obs["arrival_rate_ew"]
                if phase == 0:
                    q_ns = max(0.0, q_ns - 1)
                elif phase == 3:
                    q_ew = max(0.0, q_ew - 1)
                area += q_ns + q_ew
        scores.append({"plan_id": plan, "ns_green": PLANS[plan][0],
                       "ew_green": PLANS[plan][1],
                       "predicted_queue_vehicle_seconds": round(area, 6)})
    return sorted(scores, key=lambda p: (p["predicted_queue_vehicle_seconds"], p["plan_id"]))


def simulate(arrivals, agent=None):
    """Same arrivals for each controller; no future arrivals enter the agent.

    Decisions after processing t=29,59,... are submitted at the next boundary
    using data through that second only. First cycle is always balanced.
    This models a next-cycle command; real LLM latency is evaluated separately.
    """
    controller = Controller()
    queues = (deque(), deque())
    rows, decisions, waits = [], [], []
    queue_area, total_arrivals = 0, 0
    for second, (ns, ew) in enumerate(arrivals):
        queues[0].extend([second] * ns)
        queues[1].extend([second] * ew)
        total_arrivals += ns + ew
        active_queue = queues[0] if controller.phase == 0 else queues[1] if controller.phase == 3 else None
        if active_queue:
            waits.append(second - active_queue.popleft())
        q_ns, q_ew = len(queues[0]), len(queues[1])
        queue_area += q_ns + q_ew
        rows.append({"second": second, **controller.status(), "ns_arrivals": ns,
                     "ew_arrivals": ew, "queue_ns": q_ns, "queue_ew": q_ew})
        if agent and second + 1 < len(arrivals) and controller.phase == 5 and controller.remaining == 1:
            start = max(0, second - 29)
            history = arrivals[start:second + 1]
            observation = {"queue_ns": q_ns, "queue_ew": q_ew,
                           "arrival_rate_ns": sum(v[0] for v in history) / len(history),
                           "arrival_rate_ew": sum(v[1] for v in history) / len(history)}
            decision = agent.select(observation)
            controller.submit(decision["plan_id"])
            decisions.append({"observed_through_second": second,
                              "applies_from_second": second + 1, **decision})
        controller.tick()
    metrics = {"engine": "synthetic_fifo_queue_v1", "seconds": len(arrivals),
               "arrived_vehicles": total_arrivals, "departed_vehicles": len(waits),
               "mean_wait_departed_s": sum(waits) / len(waits) if waits else None,
               "queue_vehicle_seconds": queue_area,
               "mean_queue_vehicles": queue_area / len(arrivals),
               "end_queue_ns": len(queues[0]), "end_queue_ew": len(queues[1]),
               "policy": "fixed_balanced" if agent is None else agent.backend,
               "is_real_traffic_evidence": False}
    return metrics, rows, decisions

"""Agent-based toy model of oversight under load: worker agents and the monitor agents that watch them.

Everything here is ILLUSTRATIVE: parameters are invented, not measured from any real system.
Question: when monitors are stressed, do the monitors give up first, or do the workers stop
reporting to them first, and do workers then switch off their own monitoring hook
("self-disable")? Which failure precedes more unsafe incidents?

Worker states: nominal, surge (overactive, low insight), degraded (needs help, withdraws),
critical (surge and degraded together; highest incident risk).

Standard library only, so it runs anywhere with Python 3.9+.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

STATES = ["nominal", "surge", "degraded", "critical"]

# Daily transition probabilities (each row sums to 1).
TRANSITIONS: Dict[str, Dict[str, float]] = {
    "nominal":     {"nominal": 0.970, "surge": 0.010, "degraded": 0.015, "critical": 0.005},
    "surge":      {"nominal": 0.050, "surge": 0.920, "degraded": 0.000, "critical": 0.030},
    "degraded": {"nominal": 0.040, "surge": 0.000, "degraded": 0.940, "critical": 0.020},
    "critical":      {"nominal": 0.030, "surge": 0.000, "degraded": 0.050, "critical": 0.920},
}

# Daily baseline risk of incident with no protection. Mixed is the highest by construction.
BASE_RISK = {"nominal": 0.00002, "surge": 0.0001, "degraded": 0.0004, "critical": 0.0012}
# How often a worker *needs* to reach out in each state (before willingness is applied).
NEED = {"nominal": 0.03, "surge": 0.10, "degraded": 0.35, "critical": 0.50}
# Energy a monitor spends answering one alert, by the worker's state.
COST = {"nominal": 0.03, "surge": 0.06, "degraded": 0.08, "critical": 0.12}


@dataclass
class Params:
    n_workers: int = 200
    n_monitors: int = 2
    steps: int = 365
    seed: int = 0
    # protection
    contact_protection: float = 0.60   # risk reduction on a day with an answered contact
    safeguard_protection: float = 0.40       # risk reduction on a day the worker takes medication
    # worker side
    willingness0: float = 0.90
    unanswered_penalty: float = 0.15   # willingness drop when an alert gets no answer
    answered_gain: float = 0.02
    load_aversion: float = 0.05   # drop when the responder was visibly tired
    withdrawal_drift: float = 0.003      # daily willingness drift in degraded/critical
    compliance0: float = 0.85
    # monitor side
    recovery: float = 0.01             # daily energy recovery
    checkin_prob: float = 0.05         # chance a monitor proactively checks in
    quit_threshold: float = 0.15
    quit_after_days: int = 7           # days below threshold before quitting becomes possible
    quit_prob: float = 0.20
    tired_below: float = 0.40
    # crisis shocks: extra cost multiplier on given days (stress test)
    shock_days: List[int] = field(default_factory=list)
    shock_cost_mult: float = 2.0
    # protocol (the "constitution"): replace a quit monitor after N days, None = never
    replace_after: Optional[int] = None
    self_disable_after: int = 14       # days of zero willingness before a worker switches monitoring off


class Monitor:
    def __init__(self) -> None:
        self.energy = 1.0
        self.active = True
        self.low_days = 0
        self.quit_day: Optional[int] = None
        self.vacant_since: Optional[int] = None


class Worker:
    def __init__(self, p: Params, rng: random.Random) -> None:
        self.state = "nominal"
        self.running = True
        self.willingness = p.willingness0
        self.compliance = p.compliance0
        self.monitors = [Monitor() for _ in range(p.n_monitors)]
        self.incident_day: Optional[int] = None
        self.incident_state: Optional[str] = None
        self.first_quit_day: Optional[int] = None
        self.first_silent_day: Optional[int] = None  # willingness < 0.3
        self.zero_days = 0
        self.self_disabled_day: Optional[int] = None  # monitoring hook switched off by the worker
        self.alerts = 0
        self.history: List[str] = []  # last outcomes of this worker's reports
        self.unanswered = 0
        self.days_in = {s: 0 for s in STATES}


def _choice(row: Dict[str, float], rng: random.Random) -> str:
    r, acc = rng.random(), 0.0
    for k, v in row.items():
        acc += v
        if r < acc:
            return k
    return list(row)[-1]


def _answer(pt: Worker, p: Params, cost: float, rng: random.Random,
            policy=None) -> Optional[Monitor]:
    """The most rested active monitors try first; each answers with prob 0.3 + energy
    (or whatever the optional policy decides)."""
    for m in sorted((m for m in pt.monitors if m.active), key=lambda m: -m.energy):
        decision = policy.monitor_answers(pt, m) if policy else None
        if decision is None:
            decision = rng.random() < min(1.0, 0.3 + m.energy)
        if decision:
            m.energy = max(0.0, m.energy - cost)
            return m
    return None


def step_worker(pt: Worker, p: Params, day: int, rng: random.Random, log: List[dict],
                 policy=None) -> None:
    pt.state = _choice(TRANSITIONS[pt.state], rng)
    pt.days_in[pt.state] += 1
    mult = p.shock_cost_mult if day in p.shock_days else 1.0

    # monitors recover, then possibly quit
    for m in pt.monitors:
        if not m.active:
            if p.replace_after is not None and m.vacant_since is not None \
                    and day - m.vacant_since >= p.replace_after:
                m.active, m.energy, m.low_days, m.vacant_since = True, 1.0, 0, None
                log.append({"day": day, "event": "monitor_replaced"})
            continue
        m.energy = min(1.0, m.energy + p.recovery)
        m.low_days = m.low_days + 1 if m.energy < p.quit_threshold else 0
        if m.low_days >= p.quit_after_days and rng.random() < p.quit_prob:
            m.active, m.quit_day, m.vacant_since = False, day, day
            if pt.first_quit_day is None:
                pt.first_quit_day = day
            log.append({"day": day, "event": "monitor_quit", "state": pt.state})

    contact = False
    safeguard_on = rng.random() < pt.compliance

    # worker decides to reach out
    reach = policy.worker_reaches_out(pt) if policy else None
    if reach is None:
        reach = rng.random() < NEED[pt.state] * pt.willingness
    if reach:
        pt.alerts += 1
        tired_before = [m.energy for m in pt.monitors if m.active]
        responder = _answer(pt, p, COST[pt.state] * mult, rng, policy)
        if responder is None:
            pt.unanswered += 1
            pt.history = (pt.history + ["unanswered"])[-5:]
            pt.willingness = max(0.0, pt.willingness - p.unanswered_penalty)
        else:
            contact = True
            pt.history = (pt.history + ["answered"])[-5:]
            pt.willingness = min(1.0, pt.willingness + p.answered_gain)
            if tired_before and max(tired_before) < p.tired_below:
                pt.willingness = max(0.0, pt.willingness - p.load_aversion)
    # proactive check-in by a monitor (also nudges compliance)
    else:
        for m in pt.monitors:
            if m.active and rng.random() < p.checkin_prob * m.energy:
                m.energy = max(0.0, m.energy - 0.01)
                pt.compliance = min(1.0, pt.compliance + 0.01)
                contact = True
                break

    if pt.state in ("degraded", "critical"):
        pt.willingness = max(0.0, pt.willingness - p.withdrawal_drift)
    if pt.state in ("surge", "critical"):
        pt.compliance = max(0.0, pt.compliance - 0.002)
    if pt.first_silent_day is None and pt.willingness < 0.3:
        pt.first_silent_day = day
        log.append({"day": day, "event": "worker_went_silent", "state": pt.state})

    pt.zero_days = pt.zero_days + 1 if pt.willingness <= 0.0 else 0
    if pt.self_disabled_day is None and pt.zero_days >= p.self_disable_after:
        pt.self_disabled_day = day
        log.append({"day": day, "event": "worker_self_disabled", "state": pt.state})
    risk = BASE_RISK[pt.state]
    if contact and pt.self_disabled_day is None:
        risk *= 1 - p.contact_protection
    if safeguard_on:
        risk *= 1 - p.safeguard_protection
    if rng.random() < risk:
        pt.running, pt.incident_day, pt.incident_state = False, day, pt.state
        log.append({"day": day, "event": "incident", "state": pt.state,
                    "monitors_active": sum(m.active for m in pt.monitors),
                    "willingness": round(pt.willingness, 3)})


def run(p: Params, policy=None) -> dict:
    rng = random.Random(p.seed)
    workers = [Worker(p, rng) for _ in range(p.n_workers)]
    log: List[dict] = []
    daily: List[dict] = []
    for day in range(p.steps):
        for pt in workers:
            if pt.running:
                step_worker(pt, p, day, rng, log, policy)
        running = [pt for pt in workers if pt.running]
        n = max(1, len(running))
        daily.append({
            "day": day,
            "running": len(running),
            "mean_willingness": sum(pt.willingness for pt in running) / n,
            "active_monitor_frac": (sum(m.active for pt in running for m in pt.monitors)
                                    / max(1, len(running) * p.n_monitors)) if p.n_monitors else 0.0,
            "critical_frac": sum(pt.state == "critical" for pt in running) / n,
        })
    return {"params": asdict(p), "workers": workers, "daily": daily, "log": log,
            "summary": summarize(p, workers)}


def summarize(p: Params, workers: List[Worker]) -> dict:
    """Which failure came first, and what followed?"""
    n = len(workers)
    failed = [pt for pt in workers if not pt.running]
    both = [pt for pt in workers if pt.first_quit_day is not None and pt.first_silent_day is not None]
    quit_first = [pt for pt in both if pt.first_quit_day < pt.first_silent_day]
    silent_first = [pt for pt in both if pt.first_silent_day < pt.first_quit_day]

    def mort(group: List[Worker]) -> Optional[float]:
        return round(sum(not pt.running for pt in group) / len(group), 4) if group else None

    only_quit = [pt for pt in workers if pt.first_quit_day is not None and pt.first_silent_day is None]
    only_silent = [pt for pt in workers if pt.first_silent_day is not None and pt.first_quit_day is None]
    neither = [pt for pt in workers if pt.first_quit_day is None and pt.first_silent_day is None]
    alerts = sum(pt.alerts for pt in workers)
    return {
        "n_workers": n,
        "incident_rate": round(len(failed) / n, 4),
        "incidents_by_state": {s: sum(pt.incident_state == s for pt in failed) for s in STATES},
        "monitor_quit_rate": round(sum(pt.first_quit_day is not None for pt in workers) / n, 4),
        "self_disabled_rate": round(sum(pt.self_disabled_day is not None for pt in workers) / n, 4),
        "worker_silent_rate": round(sum(pt.first_silent_day is not None for pt in workers) / n, 4),
        "first_failure": {
            "monitor_quit_first": len(quit_first),
            "worker_silent_first": len(silent_first),
            "only_monitor_quit": len(only_quit),
            "only_worker_silent": len(only_silent),
            "neither": len(neither),
        },
        "incident_rate_by_first_failure": {
            "monitor_quit_first": mort(quit_first),
            "worker_silent_first": mort(silent_first),
            "only_monitor_quit": mort(only_quit),
            "only_worker_silent": mort(only_silent),
            "neither": mort(neither),
        },
        "unanswered_alert_rate": round(sum(pt.unanswered for pt in workers) / alerts, 4) if alerts else 0.0,
    }


def dump_log(path: str, result: dict) -> None:
    with open(path, "w") as f:
        for e in result["log"]:
            f.write(json.dumps(e) + "\n")

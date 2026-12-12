"""CLI: single run, or a sweep over monitor counts / protocols with several seeds."""
from __future__ import annotations

import argparse
import csv
import json
import os
from dataclasses import replace

from swarm_oversight.sim import Params, dump_log, run


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def sweep(base: Params, seeds: int) -> None:
    """Stress ladder: crisis windows that multiply the cost of handling a report."""
    def shock(days, mult, **kw):
        return dict(shock_days=list(range(100, 100 + days)), shock_cost_mult=mult, **kw)
    arms = [
        ("no monitors", dict(n_monitors=0)),
        ("baseline (2 monitors)", {}),
        ("shock x2, 30d", shock(30, 2)),
        ("shock x4, 60d", shock(60, 4)),
        ("shock x8, 100d", shock(100, 8)),
        ("shock x8, 100d, 1 monitor", shock(100, 8, n_monitors=1)),
        ("shock x8, 100d, 3 monitors", shock(100, 8, n_monitors=3)),
        ("shock x8, 100d, replace 14d", shock(100, 8, replace_after=14)),
    ]
    cols = ["monitor_quit_rate", "worker_silent_rate", "self_disabled_rate", "unanswered_alert_rate", "incident_rate"]
    print(f"{'arm':30}" + "".join(f"{c.replace('_rate','')[:14]:>16}" for c in cols))
    for name, kw in arms:
        res = [run(replace(base, seed=s, **kw))["summary"] for s in range(seeds)]
        print(f"{name:30}" + "".join(f"{mean([x[c] for x in res]):16.3f}" for c in cols))


def load_env(path: str = ".env") -> None:
    if os.path.exists(path):
        for line in open(path):
            k, _, v = line.strip().partition("=")
            if k and not k.startswith("#") and k not in os.environ:
                os.environ[k] = v.strip().strip("\"'")


def main() -> None:
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=200)
    ap.add_argument("--monitors", type=int, default=2)
    ap.add_argument("--steps", type=int, default=365)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--seeds", type=int, default=10, help="seeds per arm in --sweep")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--out", default="out")
    ap.add_argument("--shock-days", type=int, default=0, help="crisis window length, starting day 30")
    ap.add_argument("--shock-mult", type=float, default=8.0)
    ap.add_argument("--replace-after", type=int, default=None)
    ap.add_argument("--llm", action="store_true", help="LLM agents via OpenRouter (needs OPENROUTER_API_KEY)")
    ap.add_argument("--model", default=os.environ.get("BM_MODEL", "anthropic/claude-haiku-4.5"))
    ap.add_argument("--cap-usd", type=float, default=1.0, help="hard spend cap for --llm")
    a = ap.parse_args()
    base = Params(n_workers=a.workers, n_monitors=a.monitors, steps=a.steps, seed=a.seed,
                  shock_days=list(range(30, 30 + a.shock_days)), shock_cost_mult=a.shock_mult,
                  replace_after=a.replace_after)
    if a.sweep:
        sweep(base, a.seeds)
        return
    os.makedirs(a.out, exist_ok=True)
    policy = None
    if a.llm:
        from swarm_oversight.llm_agents import LLMPolicy, OpenRouter
        policy = LLMPolicy(OpenRouter(a.model, a.cap_usd, os.path.join(a.out, "spend.json")))
    r = run(base, policy)
    if policy:
        print(f"llm calls: {policy.client.calls}, spent ${policy.client.spent:.4f}, fallbacks: {policy.failures}")
    with open(os.path.join(a.out, "daily.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(r["daily"][0]))
        w.writeheader()
        w.writerows(r["daily"])
    dump_log(os.path.join(a.out, "events.jsonl"), r)
    with open(os.path.join(a.out, "summary.json"), "w") as f:
        json.dump({"params": r["params"], "summary": r["summary"]}, f, indent=2)
    print(json.dumps(r["summary"], indent=2))


if __name__ == "__main__":
    main()

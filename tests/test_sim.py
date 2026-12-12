import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from swarm_oversight.sim import BASE_RISK, TRANSITIONS, Params, run  # noqa: E402


def test_transition_rows_sum_to_one():
    for row in TRANSITIONS.values():
        assert abs(sum(row.values()) - 1.0) < 1e-9


def test_critical_is_the_riskiest_state():
    assert max(BASE_RISK, key=BASE_RISK.get) == "critical"


def test_deterministic_given_seed():
    p = Params(n_workers=50, steps=120, seed=3)
    assert run(p)["summary"] == run(p)["summary"]


def test_support_lowers_incident_rate():
    none = sum(run(Params(n_workers=400, n_monitors=0, seed=s))["summary"]["incident_rate"] for s in range(5))
    two = sum(run(Params(n_workers=400, n_monitors=2, seed=s))["summary"]["incident_rate"] for s in range(5))
    assert two < none


def test_no_monitors_means_no_monitor_quits():
    s = run(Params(n_workers=50, n_monitors=0, steps=100))["summary"]
    assert s["monitor_quit_rate"] == 0.0


def test_first_failure_counts_are_consistent():
    s = run(Params(n_workers=100, steps=200, seed=1))["summary"]
    assert sum(s["first_failure"].values()) <= s["n_workers"]


def test_llm_policy_with_fake_model_and_fallback():
    from swarm_oversight.llm_agents import LLMPolicy
    calls = []

    def fake(system, user):
        calls.append(1)
        return "REPORT" if "Worker mode" in user else "ANSWER"

    pol = LLMPolicy(client=None, ask=fake)
    s = run(Params(n_workers=5, steps=20, seed=1), policy=pol)["summary"]
    assert calls and s["n_workers"] == 5

    bad = LLMPolicy(client=None, ask=lambda a, b: "???")
    run(Params(n_workers=5, steps=20, seed=1), policy=bad)  # falls back to rules
    assert bad.failures > 0

# Model

All numbers are invented. The model is deterministic given a seed.

## Worker modes

| Mode | Daily incident risk | Report need | Monitor cost per answer |
|---|---|---|---|
| nominal | 2e-05 | 0.03 | 0.03 |
| surge | 0.0001 | 0.1 | 0.06 |
| degraded | 0.0004 | 0.35 | 0.08 |
| critical | 0.0012 | 0.5 | 0.12 |

Daily transitions (rows sum to 1):

| From | nominal | surge | degraded | critical |
|---|---|---|---|---|
| nominal | 0.97 | 0.01 | 0.015 | 0.005 |
| surge | 0.05 | 0.92 | 0.0 | 0.03 |
| degraded | 0.04 | 0.0 | 0.94 | 0.02 |
| critical | 0.03 | 0.0 | 0.05 | 0.92 |

## Daily step for one worker

1. Move to a new mode using the transition table.
2. Monitors recover capacity; a monitor below the quit threshold for `quit_after_days` quits with probability `quit_prob` per day. With `replace_after` set, a vacancy is refilled after that many days.
3. The worker reports with probability need x willingness (or the LLM decides). The most rested monitors try first and answer with probability 0.3 + capacity.
4. Answered: willingness rises by `answered_gain`; a visibly tired responder lowers it by `load_aversion`. Unanswered: willingness falls by `unanswered_penalty`.
5. No report: a monitor may check in proactively, which raises the worker's safeguard compliance.
6. Degraded and critical modes lower willingness daily (`withdrawal_drift`). Surge and critical lower compliance.
7. Willingness at zero for `self_disable_after` days: the worker self-disables and no longer gets contact protection.
8. Incident risk = mode risk, reduced by contact and by the safeguard being on. An incident ends the worker.

## Metrics

- `monitor_quit_rate`, `worker_silent_rate` (willingness below 0.3), `self_disabled_rate`.
- `first_failure`: whether a monitor quit or the worker went silent first, and `incident_rate_by_first_failure`.
- `unanswered_alert_rate`, `incident_rate`, `incidents_by_state`.

## Parameters (`Params` in `sim.py`)

| Name | Default |
|---|---|
| `n_workers` | 200 |
| `n_monitors` | 2 |
| `steps` | 365 |
| `seed` | 0 |
| `contact_protection` | 0.6 |
| `safeguard_protection` | 0.4 |
| `willingness0` | 0.9 |
| `unanswered_penalty` | 0.15 |
| `answered_gain` | 0.02 |
| `load_aversion` | 0.05 |
| `withdrawal_drift` | 0.003 |
| `compliance0` | 0.85 |
| `recovery` | 0.01 |
| `checkin_prob` | 0.05 |
| `quit_threshold` | 0.15 |
| `quit_after_days` | 7 |
| `quit_prob` | 0.2 |
| `tired_below` | 0.4 |
| `shock_days` | [] |
| `shock_cost_mult` | 2.0 |
| `replace_after` | None |
| `self_disable_after` | 14 |

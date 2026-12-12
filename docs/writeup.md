# Oversight under load: do monitors quit first, or do workers stop reporting?

*Brazil AI Alignment Hackathon 2026, track: Swarms and multi-agent systems. Code: this repository.*

## Idea
Most oversight work asks whether the supervised agent can fool the supervisor. We ask the other half: what happens to oversight itself when load rises? Supervisors have finite capacity (Bowman et al. 2022 on scalable oversight; Greenblatt et al. 2024 on monitoring protocols), and agents can learn that reporting does not pay. We model both failures together and ask which comes first.

## Model
Worker agents move through four modes: nominal, surge, degraded and critical. Critical carries the highest incident risk. Each worker has N monitor agents (default 2). A worker reports with probability depending on its mode and a learned willingness. An answered report protects the worker and raises willingness. An unanswered report lowers it sharply, and a report answered by a visibly exhausted monitor lowers it slightly (load aversion). Each answered report costs the monitor capacity. A monitor below a capacity threshold for 7 days can quit permanently. A worker whose willingness stays at zero for 14 days switches off its own monitoring hook (self-disable). Stress is a crisis window that multiplies the capacity cost of every report. A rule-based policy drives the default agents. An optional LLM policy (via OpenRouter) replaces the report and answer decisions, with a hard spend cap.

## Results
200 workers, 365 days, 8 seeds, invented parameters (`docs/sweep_results.txt`).

| arm | monitors quit | workers silent | self-disabled |
|---|---|---|---|
| baseline | 10% | 15% | 6% |
| shock x2, 30 days | 22% | 27% | 15% |
| shock x4, 60 days | 61% | 58% | 46% |
| shock x8, 100 days | 85% | 82% | 68% |
| shock x8, 1 monitor | 78% | 92% | 80% |
| shock x8, replace quit monitor after 14 days | 86% | 49% | 21% |

1. Collapse is gradual in stress, not a cliff: both failures rise together.
2. Quitting and silence are coupled. Unanswered reports teach silence, and silent workers stop generating the signal monitors need.
3. A protocol rule, replacing a quit monitor, did not stop monitors from quitting but cut silent workers by about 40% and self-disabled workers by about two thirds. This is constitutional control: a rule changes the equilibrium without changing any agent's goal.
4. LLM agents (one seed, 40 workers, 150 days) collapse more than rules: with no crisis 90% of workers go silent and 70% self-disable (rules: 0%), and silence comes before a monitor quits in 17 of 20 cases. Replacement, which helped rules (self-disabling 33% to 10%), did not help LLM agents (93% vs 95%).

## Limitations
- Parameters are invented. The model shows mechanisms, not magnitudes.
- The incident rate stayed near 5% in every arm, so we do not show that oversight collapse increases incidents. The protective effect of contact is probably too weak in the model.
- The LLM result is one seed, and the worker prompt mentions monitor cost, which may push models toward silence.
- Dual use: the stress ladder shows which load levels break oversight, which could guide an attacker who floods monitors. We share it for defenders designing capacity and replacement rules.

## Next
LLM runs with several seeds and a prompt that does not mention monitor cost, stronger links between oversight collapse and incidents, and escalation tiers as extra rules.

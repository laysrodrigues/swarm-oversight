# swarm-oversight

A small multi-agent simulation of **oversight under load**. Do monitor agents quit first, or do the agents they watch stop reporting? Built for the Brazil AI Alignment Hackathon 2026, track *Swarms and multi-agent systems*.

**Headline result.** When every report becomes 8 times more expensive for 100 days, 85% of monitors quit, 82% of workers go silent and 68% switch off their own monitoring. Replacing a quit monitor after 14 days leaves quitting unchanged but cuts silence to 49% and self-disabling to 21%. All parameters are invented: the results show mechanisms, not magnitudes for any real system.

## How it works
- **Workers** move daily between four modes: `nominal`, `surge`, `degraded`, `critical` (highest incident risk).
- A worker **reports** to its monitors with probability (mode need) x (learned willingness). Answered reports protect it and raise willingness. Unanswered reports lower it.
- **Monitors** (default 2 per worker) spend capacity on every answered report. Below the capacity threshold for 7 days they can quit for good.
- A worker whose willingness stays at zero for 14 days **self-disables**: it switches off its own monitoring hook.
- **Stress** is a crisis window that multiplies the capacity cost of each report. The **protocol rule** replaces a quit monitor after N days.
- Agents follow rules by default. An optional **LLM policy** decides each report and answer from abstract state only, with a hard spend cap.

Details and every parameter: [docs/model.md](docs/model.md).

## Quick start
Python 3.9+, standard library only (pytest optional).

    git clone https://github.com/laysrodrigues/swarm-oversight && cd swarm-oversight
    python3 run.py --sweep --seeds 8          # stress ladder, prints the results table
    python3 run.py --workers 200 --steps 365  # single run -> out/summary.json, daily.csv, events.jsonl
    python3 -m pytest -q                      # tests (or call tests/test_sim.py functions directly)

Useful flags: `--monitors N`, `--shock-days D` (crisis window length, starts day 30), `--shock-mult X`, `--replace-after N`, `--seed S`.

### LLM agents (optional, costs money)
    export OPENROUTER_API_KEY=...             # or put it in a local .env (git-ignored)
    python3 run.py --llm --workers 10 --steps 30 --cap-usd 1

`--cap-usd` is a hard cap on spend, tracked in `out/<run>/spend.json`. The model sees only abstract state (mode, recent report outcomes, capacity) and answers one word. If a reply is malformed, the run falls back to the rule and counts it.

## Results (rule-based agents, 8 seeds, 200 workers, 365 days)
| Arm | Monitors quit | Workers silent | Self-disabled |
|---|---|---|---|
| Baseline, 2 monitors | 10% | 15% | 6% |
| Cost x4, 60 days | 61% | 58% | 46% |
| Cost x8, 100 days | 85% | 82% | 68% |
| Cost x8, 1 monitor | 78% | 92% | 80% |
| Cost x8, 3 monitors | 83% | 74% | 64% |
| Cost x8, replace quit monitor after 14 days | 86% | 49% | 21% |

Raw output: [docs/sweep_results.txt](docs/sweep_results.txt).

## Results with LLM agents (1 seed, 40 workers, 150 days, about $5.50 total)
| Agents / arm | Monitors quit | Workers silent | Self-disabled |
|---|---|---|---|
| Rules, no crisis | 0% | 0% | 0% |
| Rules, crisis | 83% | 60% | 33% |
| Rules, crisis + replacement | 85% | 35% | 10% |
| LLM, no crisis | 53% | 90% | 70% |
| LLM, crisis | 100% | 100% | 93% |
| LLM, crisis + replacement | 100% | 100% | 95% |

LLM workers went silent before a monitor quit in 17 of 20 cases without a crisis, while rule-based monitors quit first. Replacement helped rule-based agents but not LLM agents. Model: `anthropic/claude-haiku-4.5` via OpenRouter.

## Limitations
- Parameters are invented, not measured.
- The incident rate stays near 5% in every arm, so the model does not show that oversight collapse causes harm.
- LLM evidence is a single seed with 40 workers. The worker prompt mentions monitor cost, which may push models toward silence, so treat it as prompt-sensitive.
- Dual use: the stress ladder shows which load levels break oversight. It is shared for defenders sizing capacity and replacement rules.

## Repository map
| Path | What it holds |
|---|---|
| `swarm_oversight/sim.py` | The simulation: modes, reporting, monitors, summary metrics |
| `swarm_oversight/llm_agents.py` | OpenRouter client with spend cap, LLM policy with rule fallback |
| `run.py` | CLI: single run, `--sweep` stress ladder, `--llm` |
| `tests/test_sim.py` | Determinism, risk ordering, protection, LLM fallback |
| `docs/model.md` | Full model and parameter table |
| `docs/writeup.md` | Two-page write-up draft |
| `docs/fit.md` | Mapping to the hackathon tracks |
| `docs/pitch_script.md` | Three-minute pitch script |

## References
- Greenblatt et al. (2024). [AI Control: Improving Safety Despite Intentional Subversion](https://arxiv.org/abs/2312.06942). ICML 2024.
- Hammond et al. (2025). [Multi-Agent Risks from Advanced AI](https://arxiv.org/abs/2502.14143). Cooperative AI Foundation.
- Bowman et al. (2022). [Measuring Progress on Scalable Oversight for Large Language Models](https://arxiv.org/abs/2211.03540).

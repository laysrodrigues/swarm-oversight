# swarm-oversight

Toy multi-agent simulation of **oversight under load**, for the Brazil AI Alignment Hackathon 2026 (track: Swarms and multi-agent systems).

Worker agents move through four modes (nominal, surge, degraded, critical; critical has the highest incident risk). Each worker has N monitor agents. A worker protects itself by reporting to its monitors and keeping a safeguard on. Monitors spend capacity on each report and can burn out and quit. A worker whose willingness to report stays at zero for 14 days **switches off its own monitoring hook** (self-disable).

**Question:** under rising stress, do monitors give up first, or do workers stop reporting first, and when does the system collapse into self-disabled workers? Does a protocol rule (replace a quit monitor after 14 days) change the equilibrium?

All parameters are invented. This is a conceptual model, not a prediction about any real system.

## Run
    python3 run.py --sweep --seeds 8      # stress ladder, see docs/sweep_results.txt
    python3 run.py                        # single run -> out/{summary.json,daily.csv,events.jsonl}
    python3 run.py --llm --workers 10 ... # LLM agents via OpenRouter, needs OPENROUTER_API_KEY in env or .env
    python3 -c "import tests.test_sim as t; [getattr(t,n)() for n in dir(t) if n.startswith('test_')]"

## Result (8 seeds, 200 workers, 365 days)
| arm | monitors quit | workers silent | self-disabled |
|---|---|---|---|
| baseline | 10% | 15% | 6% |
| shock x4, 60d | 61% | 58% | 46% |
| shock x8, 100d | 85% | 82% | 68% |
| shock x8, replace 14d | 86% | 49% | 21% |

Replacement does not stop monitors from quitting, but it cuts silent workers by about 40% and self-disabled workers by about two thirds. The incident rate stayed near 5% in every arm, so this model does not show that oversight collapse raises incidents; that link is an open limitation.

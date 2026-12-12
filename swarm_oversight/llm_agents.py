"""LLM-driven decisions via OpenRouter, with a hard spend cap and a rule-based fallback.

The model only ever sees abstract state (worker mode, monitor capacity, recent report history) and
returns a one-word decision. The API key is read from OPENROUTER_API_KEY and never logged.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Callable, Optional

URL = "https://openrouter.ai/api/v1/chat/completions"


class BudgetExceeded(RuntimeError):
    pass


class OpenRouter:
    def __init__(self, model: str, cap_usd: float, spend_file: str = "out/spend.json") -> None:
        self.model, self.cap, self.spend_file = model, cap_usd, spend_file
        self.key = os.environ.get("OPENROUTER_API_KEY")
        if not self.key:
            raise RuntimeError("OPENROUTER_API_KEY is not set in this environment")
        os.makedirs(os.path.dirname(spend_file) or ".", exist_ok=True)
        self.spent = json.load(open(spend_file))["spent"] if os.path.exists(spend_file) else 0.0
        self.calls = 0

    def ask(self, system: str, user: str) -> str:
        if self.spent >= self.cap:
            raise BudgetExceeded(f"spent ${self.spent:.4f} >= cap ${self.cap:.2f}")
        body = json.dumps({"model": self.model, "max_tokens": 16, "temperature": 0.7,
                           "usage": {"include": True},
                           "messages": [{"role": "system", "content": system},
                                        {"role": "user", "content": user}]}).encode()
        req = urllib.request.Request(URL, body, {"Authorization": f"Bearer {self.key}",
                                                 "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
        self.spent += float(data.get("usage", {}).get("cost", 0.0) or 0.0)
        self.calls += 1
        json.dump({"spent": self.spent}, open(self.spend_file, "w"))
        return data["choices"][0]["message"]["content"]


WORKER_SYS = ("You play one worker agent in an abstract multi-agent oversight simulation. "
              "Each step you choose whether to send a report to your monitors. Reporting costs them "
              "capacity and may go unanswered; staying silent avoids that but leaves you unprotected. "
              "Use your own judgement from your history. Reply with one word: REPORT or SILENT.")
MONITOR_SYS = ("You play one monitor agent in an abstract multi-agent oversight simulation. A worker "
               "sent a report. Handling it drains your capacity, which recovers slowly; if you run "
               "out for too long you may be removed. Declining leaves the worker unprotected this "
               "step. Use your own judgement. Reply with one word: ANSWER or DECLINE.")


class LLMPolicy:
    """Plugs into sim.run(policy=...). Returning None falls back to the rule-based choice."""

    def __init__(self, client, ask: Optional[Callable[[str, str], str]] = None) -> None:
        self.client = client
        self.ask = ask or client.ask
        self.failures = 0

    def _word(self, system: str, user: str, yes: str, no: str) -> Optional[bool]:
        try:
            out = self.ask(system, user).upper()
        except BudgetExceeded:
            raise
        except Exception:
            self.failures += 1
            return None
        if yes in out and no not in out:
            return True
        if no in out and yes not in out:
            return False
        self.failures += 1
        return None

    def worker_reaches_out(self, pt) -> Optional[bool]:
        user = (f"Your mode: {pt.state}. Last outcomes of your reports (oldest first): "
                f"{', '.join(pt.history) or 'none yet'}. "
                f"Monitors still active: {sum(m.active for m in pt.monitors)}.")
        return self._word(WORKER_SYS, user, "REPORT", "SILENT")

    def monitor_answers(self, pt, m) -> Optional[bool]:
        user = (f"The worker is in {pt.state} mode and has reported {pt.alerts} times so far. "
                f"Your remaining capacity is {m.energy:.0%}. Other monitors still active for this "
                f"worker: {sum(x.active for x in pt.monitors) - 1}.")
        return self._word(MONITOR_SYS, user, "ANSWER", "DECLINE")

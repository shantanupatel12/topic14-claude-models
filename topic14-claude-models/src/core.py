"""Shared guardrails: config, tracing, retry, token budget, output validation."""
import json, os, time, uuid
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-6")
PRICE_IN = float(os.getenv("CLAUDE_PRICE_IN", "2"))    # USD per 1M tokens
PRICE_OUT = float(os.getenv("CLAUDE_PRICE_OUT", "10"))
TIMEOUT = float(os.getenv("CALL_TIMEOUT", "60"))
BUDGET = int(os.getenv("TOKEN_BUDGET", "20000"))
TRANSIENT = {"APITimeoutError", "APIConnectionError", "RateLimitError",
             "InternalServerError", "OverloadedError"}

class BudgetExceeded(Exception): pass
class InvalidOutput(Exception): pass

class Trace:
    def __init__(self, name: str):
        self.path = ROOT / "traces" / f"{name}-{uuid.uuid4().hex[:8]}.json"
        self.events: list[dict] = []

    def log(self, event: str, **data: Any) -> None:
        self.events.append({"ts": time.time(), "event": event, **data})
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(self.events, indent=2, default=str))
        print(f"[{event}] {json.dumps(data, default=str)[:300]}")

def retry(fn: Callable, trace: Trace, attempts: int = 3, base: float = 1.0) -> Any:
    for n in range(1, attempts + 1):
        try:
            return fn()
        except Exception as e:
            name = type(e).__name__
            if name == "APITimeoutError":
                trace.log("timeout_fired", attempt=n)
            if name not in TRANSIENT or n == attempts:
                trace.log("call_failed", error=name, detail=str(e)[:200])
                raise
            delay = base * 2 ** (n - 1)
            trace.log("retry", attempt=n, error=name, sleep_s=delay)
            time.sleep(delay)

def cost(tokens_in: int, tokens_out: int) -> float:
    return round((tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1e6, 6)

def quarantine(reason: str, raw: str, trace: Trace) -> None:
    path = ROOT / "quarantine" / f"{uuid.uuid4().hex[:8]}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"reason": reason, "raw": raw}))
    trace.log("quarantined", reason=reason, file=path.name)
    raise InvalidOutput(reason)

def text_of(response: Any) -> str:
    return "".join(b.text for b in response.content if b.type == "text").strip()

def make_client() -> Any:
    import anthropic
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("Set the ANTHROPIC_API_KEY environment variable")
    return anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"], max_retries=0)

def call(client: Any, trace: Trace, messages: list, *, system: str,
         max_tokens: int = 1024, budget: int = BUDGET,
         timeout: float = TIMEOUT, **extra: Any) -> Any:
    """One guarded Claude call. `system` is top-level, never a message."""
    req = dict(model=MODEL, system=system, messages=messages, **extra)
    need = retry(lambda: client.messages.count_tokens(timeout=timeout, **req), trace).input_tokens
    if need + max_tokens > budget:
        trace.log("budget_rejected", needed=need + max_tokens, budget=budget)
        raise BudgetExceeded(f"needs {need + max_tokens} tokens, budget {budget}")
    start = time.perf_counter()
    r = retry(lambda: client.messages.create(max_tokens=max_tokens, timeout=timeout, **req), trace)
    trace.log("model_call", model=MODEL, stop_reason=r.stop_reason,
              latency_s=round(time.perf_counter() - start, 2),
              input_tokens=r.usage.input_tokens, output_tokens=r.usage.output_tokens,
              cost_usd=cost(r.usage.input_tokens, r.usage.output_tokens))
    return r

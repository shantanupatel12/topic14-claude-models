"""Writes evidence for every guardrail. Retry and step limit use injected faults."""
from types import SimpleNamespace as NS
from .core import BudgetExceeded, InvalidOutput, Trace, call, make_client, quarantine, retry
from . import task2_tool_use as t2

class RateLimitError(Exception): pass

def main() -> None:
    trace = Trace("guardrails")
    fails = iter([1, 1])
    def flaky():
        if next(fails, None):
            raise RateLimitError("injected fault")
        return "ok"
    retry(flaky, trace, base=0.2)
    try:
        quarantine("injected empty output", "", trace)
    except InvalidOutput:
        pass
    block = NS(type="tool_use", id="t", name="word_count", input={"text": "a b"})
    reply = NS(content=[block], stop_reason="tool_use", usage=NS(input_tokens=1, output_tokens=1))
    loop = NS(messages=NS(create=lambda **k: reply, count_tokens=lambda **k: NS(input_tokens=1)))
    print(t2.run("injected loop", client=loop, max_hops=2))
    client = make_client()
    msg = [{"role": "user", "content": "hi"}]
    for kwargs in ({"budget": 5}, {"timeout": 0.001}):
        try:
            call(client, trace, msg, system="x", **kwargs)
        except BudgetExceeded:
            pass
        except Exception as e:
            print("expected failure:", type(e).__name__)

if __name__ == "__main__":
    main()

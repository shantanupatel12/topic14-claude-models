import sys
from typing import Any
from .core import Trace, call, make_client, quarantine, text_of

SYSTEM = "You are a precise agent. Answer briefly."

def run(prompt: str, client: Any = None) -> str:
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    trace = Trace("task1")
    r = call(client or make_client(), trace, [{"role": "user", "content": prompt}], system=SYSTEM)
    text = text_of(r)
    if r.stop_reason != "end_turn" or not text:
        quarantine(f"unusable response: {r.stop_reason}", text, trace)
    return text

if __name__ == "__main__":
    print(run(" ".join(sys.argv[1:]) or "What is a system prompt?"))

from typing import Any
from .core import Trace, call, make_client, text_of
from .task2_tool_use import SYSTEM, TOOLS

def handle(r: Any) -> dict:
    """Branch explicitly on every stop reason."""
    match r.stop_reason:
        case "end_turn":
            return {"status": "complete", "text": text_of(r)}
        case "max_tokens":
            return {"status": "truncated", "text": "", "note": "raise max_tokens and retry"}
        case "tool_use":
            return {"status": "needs_tool",
                    "tools": [b.name for b in r.content if b.type == "tool_use"]}
        case other:
            return {"status": "error", "note": f"unhandled stop_reason: {other}"}

CASES = [("Say hello.", 1024), ("Write a long essay about rivers.", 16),
         ("Use word_count on: one two three", 1024)]

def run(client: Any = None) -> list[dict]:
    client, trace = client or make_client(), Trace("task3")
    out = []
    for prompt, limit in CASES:
        r = call(client, trace, [{"role": "user", "content": prompt}],
                 system=SYSTEM, tools=TOOLS, max_tokens=limit)
        result = {"prompt": prompt, "stop_reason": r.stop_reason, **handle(r)}
        trace.log("branch", **result)
        out.append(result)
    return out

if __name__ == "__main__":
    for row in run():
        print(row)

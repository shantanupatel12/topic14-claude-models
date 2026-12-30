import sys
from typing import Any
from .core import Trace, call, make_client, quarantine, text_of

SYSTEM = "You are a precise agent. Use tools for counting."
TOOLS = [{"name": "word_count", "description": "Count words in text.",
          "input_schema": {"type": "object", "properties": {"text": {"type": "string"}},
                           "required": ["text"]}}]

def word_count(text: str) -> str:
    return str(len(text.split()))

IMPL = {"word_count": word_count}

def execute(block: Any, trace: Trace) -> dict:
    result = {"type": "tool_result", "tool_use_id": block.id}
    fn = IMPL.get(block.name)
    if fn is None or not isinstance(block.input.get("text"), str):
        result |= {"content": "unknown tool or invalid input", "is_error": True}
    else:
        result["content"] = fn(block.input["text"])
    trace.log("tool_call", name=block.name, input=block.input, result=result["content"])
    return result

def run(goal: str, client: Any = None, max_hops: int = 5) -> str:
    if not goal.strip():
        raise ValueError("goal must not be empty")
    client, trace = client or make_client(), Trace("task2")
    msgs: list = [{"role": "user", "content": goal}]
    for _ in range(max_hops):
        r = call(client, trace, msgs, system=SYSTEM, tools=TOOLS)
        msgs.append({"role": "assistant", "content": r.content})
        if r.stop_reason == "tool_use":
            msgs.append({"role": "user", "content": [
                execute(b, trace) for b in r.content if b.type == "tool_use"]})
            continue
        text = text_of(r)
        if r.stop_reason != "end_turn" or not text:
            quarantine(f"unusable response: {r.stop_reason}", text, trace)
        return text
    trace.log("step_limit", max_hops=max_hops)
    return "hop limit reached"

if __name__ == "__main__":
    print(run(" ".join(sys.argv[1:]) or "How many words are in: the quick brown fox jumps?"))

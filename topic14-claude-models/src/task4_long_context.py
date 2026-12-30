import json, time
from typing import Any
from .core import MODEL, ROOT, Trace, call, cost, make_client, quarantine, text_of

SECRET = "ORCHID-7319"
SYSTEM = "Answer only from the document. Reply with the code alone."

def build_document(lines: int) -> str:
    rows = [f"Record {i}: warehouse {i % 17} shipped {i * 7 % 500} units; inspection passed."
            for i in range(lines)]
    rows.insert(lines // 2, f"Audit note: the vault access code is {SECRET}.")
    return "\n".join(rows)

def run(client: Any = None, target: int = 100_000) -> dict:
    client, trace = client or make_client(), Trace("task4")
    lines, tokens, doc = 4000, 0, ""
    for _ in range(6):
        doc = build_document(lines)
        tokens = client.messages.count_tokens(
            model=MODEL, messages=[{"role": "user", "content": doc}]).input_tokens
        if tokens >= target:
            break
        lines = int(lines * target / max(tokens, 1) * 1.05) + 1
    if tokens < target:
        raise RuntimeError(f"document only reached {tokens} tokens")
    start = time.perf_counter()
    r = call(client, trace, [{"role": "user", "content": f"<document>\n{doc}\n</document>\nWhat is the vault access code?"}],
             system=SYSTEM, budget=200_000, timeout=180, max_tokens=2048)
    latency = round(time.perf_counter() - start, 2)
    answer = text_of(r)
    if SECRET not in answer:
        quarantine("needle not found", answer, trace)
    report = {"model": MODEL, "input_tokens": r.usage.input_tokens,
              "output_tokens": r.usage.output_tokens, "latency_s": latency,
              "cost_usd": cost(r.usage.input_tokens, r.usage.output_tokens), "answer": answer}
    (ROOT / "artifacts" / "long_context.json").write_text(json.dumps(report, indent=2))
    return report

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

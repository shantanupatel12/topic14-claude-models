import os, time
from typing import Any
from .core import ROOT, TIMEOUT, Trace, call, make_client, retry, text_of

SYSTEM = "You are a precise assistant. Answer in one short line."
PROMPTS = [  # (prompt, expected substring)
    ("What is 17 * 23?", "391"), ("Capital of Australia?", "canberra"),
    ("Reverse the word 'stressed'.", "desserts"), ("Chemical symbol for gold?", "au"),
    ("How many days in a leap year?", "366"), ("Next number: 2, 4, 8, 16, ?", "32"),
    ("Opposite of 'ascend'?", "descend"), ("What is 15% of 200?", "30"),
    ("Which planet is called the Red Planet?", "mars"),
    ("Return only this JSON: {\"ok\": true}", "\"ok\""),
]

def openai_client() -> Any:
    from openai import OpenAI
    if not (os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL")):
        raise RuntimeError("Set OPENAI_API_KEY and OPENAI_MODEL")
    return OpenAI(max_retries=0, timeout=TIMEOUT)

def ask_openai(client: Any, prompt: str, trace: Trace) -> tuple[str, str, int]:
    r = retry(lambda: client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL"), max_completion_tokens=1024,
        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]), trace)
    c = r.choices[0]
    trace.log("openai_call", finish_reason=c.finish_reason, tokens=r.usage.total_tokens)
    return (c.message.content or "").strip(), c.finish_reason, r.usage.total_tokens

def ask_claude(client: Any, prompt: str, trace: Trace) -> tuple[str, str, int]:
    r = call(client, trace, [{"role": "user", "content": prompt}], system=SYSTEM)
    return text_of(r), r.stop_reason, r.usage.input_tokens + r.usage.output_tokens

def run(claude: Any = None, oai: Any = None) -> str:
    claude, oai, trace = claude or make_client(), oai or openai_client(), Trace("task5")
    rows = ["| # | Vendor | Correct | Stop | Tokens | Latency s | Answer |", "|--|--|--|--|--|--|--|"]
    score = {"Claude": 0, "OpenAI": 0}
    for i, (prompt, expected) in enumerate(PROMPTS, 1):
        for vendor, fn, client in (("Claude", ask_claude, claude), ("OpenAI", ask_openai, oai)):
            start = time.perf_counter()
            try:
                text, stop, tokens = fn(client, prompt, trace)
            except Exception as e:
                text, stop, tokens = f"ERROR {type(e).__name__}", "error", 0
            ok = stop in ("end_turn", "stop") and expected in text.lower()
            score[vendor] += ok
            clean = text.replace("|", "/").replace("\n", " ")[:60]
            rows.append(f"| {i} | {vendor} | {'yes' if ok else 'no'} | {stop} | {tokens} | "
                        f"{time.perf_counter() - start:.2f} | {clean} |")
    table = "\n".join(rows) + f"\n\nCorrect out of {len(PROMPTS)}: {score}\n"
    (ROOT / "artifacts" / "cross_vendor_diff.md").write_text(table)
    return table

if __name__ == "__main__":
    print(run())

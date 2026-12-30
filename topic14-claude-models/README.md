# Topic 14: Claude Models in Code

## Setup (Python 3.10+)
    python -m venv .venv
    source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...     # PowerShell: $env:ANTHROPIC_API_KEY="..."
    export OPENAI_API_KEY=...
    export OPENAI_MODEL=...          # an OpenAI chat model your account can use

## Run
| What | Command | Evidence |
|--|--|--|
| Task 1 SDK setup | `python -m src.task1_sdk_setup` | traces/ |
| Task 2 Tool use | `python -m src.task2_tool_use` | traces/ |
| Task 3 Stop reasons | `python -m src.task3_stop_reasons` | traces/ |
| Task 4 Long context | `python -m src.task4_long_context` | artifacts/long_context.json |
| Task 5 Cross-vendor | `python -m src.task5_cross_diff` | artifacts/cross_vendor_diff.md |
| Guardrail logs | `python -m src.guardrail_demo` | traces/, quarantine/ |
| Web dashboard | `python -m src.web` | http://127.0.0.1:8000 |
| Tests (no keys needed) | `pytest -v` | below |

Save terminal output with `... | tee evidence/task1.txt`.
Secret check: `grep -rnE "sk-[A-Za-z0-9_-]{20,}" . --exclude-dir=.venv` should print nothing.

Settings: `CLAUDE_MODEL`, `CLAUDE_PRICE_IN`, `CLAUDE_PRICE_OUT` (default 2 and 10 USD per 1M tokens),
`CALL_TIMEOUT`, `TOKEN_BUDGET`. The dashboard listens on localhost only, because it spends your API credit.

## Reflection
The project wraps every Claude call in one guarded function, so budget checks, timeouts, retries and
tracing behave the same in all five tasks. The main difference from OpenAI is message shape. Claude takes
the system prompt as a top-level parameter, returns a list of content blocks, and expects tool results
inside a user message that references each tool_use id. OpenAI's Chat Completions API places the system
prompt in the messages list and reports a finish_reason instead of a stop_reason. The assistant content
must be appended unchanged before tool results, otherwise the next request is invalid.

Stop reasons are handled explicitly: a normal end is returned, truncation is never passed on as an
answer, tool requests are executed, and anything unexpected is reported as an error. Output that fails
validation is written to a quarantine folder.

Testing uses fake clients, which makes success and failure paths repeatable and free. These tests prove
the control flow, not model behaviour, so live runs are still required for latency, cost and the vendor
comparison. The long-context test plants one code in the middle of a synthetic document. This is easy to
score but simpler than real documents. Likewise, the ten comparison prompts use substring matching, which
can accept a wrong answer containing the expected text.

Improvements would include realistic documents, repeated trials with median latency, prompt caching,
stricter graders and streaming in the dashboard.

## Test output
Run `pytest -v | tee evidence/pytest.txt` and paste the result here.

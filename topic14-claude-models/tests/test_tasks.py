from types import SimpleNamespace as NS
import pytest
from src import core, task1_sdk_setup as t1, task2_tool_use as t2
from src import task3_stop_reasons as t3, task4_long_context as t4, task5_cross_diff as t5
from .conftest import fake, reply

def test_task1_system_is_top_level():
    c = fake(reply("hi"))
    assert t1.run("x", c) == "hi"
    assert c.seen[0]["system"] and c.seen[0]["messages"][0]["role"] == "user"

def test_task1_empty_output_quarantined():
    with pytest.raises(core.InvalidOutput):
        t1.run("x", fake(reply("")))

def test_task2_tool_result_returned():
    c = fake(reply(stop="tool_use", tool={"text": "a b c"}), reply("3"))
    assert t2.run("count", c) == "3"
    assert c.seen[1]["messages"][2]["content"][0]["content"] == "3"

def test_task2_step_limit():
    c = fake(reply(stop="tool_use", tool={"text": "a"}))
    assert t2.run("count", c, max_hops=1) == "hop limit reached"

def test_task3_branches():
    c = fake(reply("hello"), reply("cut", "max_tokens"), reply(stop="tool_use", tool={"text": "a"}))
    assert [r["status"] for r in t3.run(c)] == ["complete", "truncated", "needs_tool"]

def test_task3_unknown_reason():
    assert t3.handle(reply("x", "refusal"))["status"] == "error"

def test_task4_reports_cost():
    result = t4.run(fake(reply(t4.SECRET), tokens=100_500))
    assert result["cost_usd"] > 0

def test_task4_budget_rejected():
    with pytest.raises(core.BudgetExceeded):
        t4.run(fake(tokens=300_000))

def oai(text):
    r = NS(choices=[NS(message=NS(content=text), finish_reason="stop")], usage=NS(total_tokens=5))
    return NS(chat=NS(completions=NS(create=lambda **kw: r)))

def test_task5_table_has_both_vendors():
    table = t5.run(fake(*[reply("391")] * 10), oai("391"))
    assert "| Claude | yes" in table and "| OpenAI | yes" in table

def test_task5_vendor_failure_recorded():
    assert "ERROR IndexError" in t5.run(fake(), oai("391"))

def test_retry_recovers_then_gives_up():
    class RateLimitError(Exception): pass
    calls = []
    def boom():
        calls.append(1)
        raise RateLimitError()
    with pytest.raises(RateLimitError):
        core.retry(boom, core.Trace("t"), base=0)
    assert len(calls) == 3

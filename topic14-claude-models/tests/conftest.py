from types import SimpleNamespace as NS
import pytest
from src import core

@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    """Keep test traces and artifacts out of the real folders."""
    (tmp_path / "artifacts").mkdir()
    for name in ("src.core", "src.task4_long_context", "src.task5_cross_diff"):
        monkeypatch.setattr(name + ".ROOT", tmp_path)

def reply(text="", stop="end_turn", tool=None):
    block = NS(type="tool_use", id="t1", name="word_count", input=tool) if tool else NS(type="text", text=text)
    return NS(content=[block], stop_reason=stop, usage=NS(input_tokens=10, output_tokens=5))

def fake(*replies, tokens=10):
    queue, seen = list(replies), []
    def create(**kw):
        seen.append(kw)
        return queue.pop(0)
    return NS(messages=NS(create=create, count_tokens=lambda **kw: NS(input_tokens=tokens)), seen=seen)

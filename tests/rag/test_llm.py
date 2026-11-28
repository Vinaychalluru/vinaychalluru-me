import asyncio
from types import SimpleNamespace

from rag.llm import ClaudeClient


class _FakeStream:
    def __init__(self, tokens, stop_reason):
        self._tokens, self._stop = tokens, stop_reason

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    @property
    async def text_stream(self):  # property returning an async generator, like the SDK
        for t in self._tokens:
            yield t

    async def get_final_message(self):
        return SimpleNamespace(stop_reason=self._stop)


def _client(tokens, stop_reason, **kw):
    llm = ClaudeClient(api_key="x", model="claude-sonnet-5-5", **kw)
    calls = []

    def stream(**kwargs):
        calls.append(kwargs)
        return _FakeStream(tokens, stop_reason)

    llm._client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(stream=stream)))
    return llm, calls


def _run(llm, messages):
    async def go():
        return [t async for t in llm.stream(messages)]
    return asyncio.run(go())


MSGS = [{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"}]


def test_sends_effort_fallback_and_system():
    llm, calls = _client(["Hel", "lo"], "end_turn", effort="low", fallback_model="claude-sonnet-5")
    assert _run(llm, MSGS) == ["Hel", "lo"]
    kw = calls[0]
    assert kw["system"] == "sys" and kw["messages"] == [{"role": "user", "content": "hi"}]
    assert kw["output_config"] == {"effort": "low"}
    assert kw["fallbacks"] == [{"model": "claude-sonnet-5"}]
    assert kw["betas"] == ["server-side-fallback-2026-07-01"]


def test_empty_settings_omit_optional_params():
    llm, calls = _client(["ok"], "end_turn", effort="", fallback_model="")
    _run(llm, MSGS)
    assert not {"output_config", "fallbacks", "betas"} & calls[0].keys()


def test_refusal_yields_polite_message():
    llm, _ = _client([], "refusal")
    out = _run(llm, MSGS)
    assert len(out) == 1 and "can't help" in out[0]

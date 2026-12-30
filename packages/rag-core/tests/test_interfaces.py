"""rag-core contracts: AccessFilter, providers (mock + OpenAI with a fake client), boundaries."""

import math
import re
from pathlib import Path
from types import SimpleNamespace

import openai
import pytest
from pydantic import BaseModel

from rag_core.interfaces import (
    AccessFilter,
    Embedder,
    EmbeddingError,
    LLMClient,
    LLMError,
    LLMTimeout,
    require_access,
)
from rag_core.providers.mock import MockEmbedder, MockLLM
from rag_core.providers.openai import OpenAIEmbedder, OpenAILLM


class Answer(BaseModel):
    answer: str


# ---------- AccessFilter ----------

def test_access_filter_is_required_for_search():
    with pytest.raises(TypeError):
        require_access(None)  # forgot to pass it
    with pytest.raises(TypeError):
        require_access("d.visibility = 'public'")  # raw string is not accepted either
    f = AccessFilter(sql="d.visibility = 'public'")
    assert require_access(f) is f


def test_access_filter_rejects_empty_sql():
    with pytest.raises(ValueError):
        AccessFilter(sql="   ")


def test_access_filter_cannot_be_widened_after_creation():
    params = {"acl_dept": "Sales"}
    f = AccessFilter(sql="d.department = %(acl_dept)s", params=params)
    params["acl_dept"] = "HR"  # mutating the original dict does not leak in
    assert f.params["acl_dept"] == "Sales"
    with pytest.raises(TypeError):
        f.params["acl_dept"] = "HR"  # read-only
    with pytest.raises(AttributeError):
        f.sql = "TRUE"  # frozen


def test_unrestricted_needs_a_reason():
    with pytest.raises(ValueError):
        AccessFilter.unrestricted("")
    assert AccessFilter.unrestricted("reindex job").label == "unrestricted:reindex job"


# ---------- Mock providers ----------

def cos(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_mock_embedder_is_deterministic_normalized_and_lexical():
    e = MockEmbedder()
    assert isinstance(e, Embedder)
    a, b, c = e.embed(["nghỉ phép năm 14 ngày", "số ngày nghỉ phép năm", "cổng VPN WireGuard"])
    assert len(a) == 1536 and math.isclose(cos(a, a), 1.0, rel_tol=1e-9)
    assert e.embed(["nghỉ phép năm 14 ngày"])[0] == a
    assert cos(a, b) > cos(a, c)  # shared words -> closer


def test_mock_embedder_fault():
    with pytest.raises(EmbeddingError):
        MockEmbedder(fail=True).embed(["x"])


def test_mock_llm_returns_programmed_answer_and_records_prompt():
    llm = MockLLM(responses=[Answer(answer="14 ngày")])
    assert isinstance(llm, LLMClient)
    r = llm.complete(system="sys", user="hỏi phép năm", schema=Answer)
    assert r.output.answer == "14 ngày"
    assert llm.calls == [("sys", "hỏi phép năm")]


@pytest.mark.parametrize(("fault", "exc"), [("timeout", LLMTimeout), ("error", LLMError)])
def test_mock_llm_faults(fault, exc):
    with pytest.raises(exc):
        MockLLM(fault=fault).complete(system="", user="", schema=Answer)


# ---------- OpenAI providers with a fake client (no network, no cost) ----------

class FakeEmbeddings:
    def __init__(self, fail=None):
        self.batches, self.fail = [], fail

    def create(self, model, input):
        if self.fail:
            raise self.fail
        self.batches.append(input)
        # return out of order on purpose: provider must sort by index
        data = [SimpleNamespace(index=i, embedding=[float(i)] * 4) for i in range(len(input))]
        return SimpleNamespace(data=list(reversed(data)))


def test_openai_embedder_batches_and_keeps_order():
    fake = FakeEmbeddings()
    e = OpenAIEmbedder(dim=4, batch_size=2, client=SimpleNamespace(embeddings=fake))
    vecs = e.embed(["a", "b", "c"])
    assert fake.batches == [["a", "b"], ["c"]]
    assert [v[0] for v in vecs] == [0.0, 1.0, 0.0]


def test_openai_embedder_maps_errors():
    fail = openai.APIConnectionError(request=None)
    e = OpenAIEmbedder(dim=4, client=SimpleNamespace(embeddings=FakeEmbeddings(fail=fail)))
    with pytest.raises(EmbeddingError):
        e.embed(["a"])


class FakeResponses:
    def __init__(self, result=None, fail=None):
        self.result, self.fail, self.kwargs = result, fail, None

    def parse(self, **kwargs):
        self.kwargs = kwargs
        if self.fail:
            raise self.fail
        return self.result


def test_openai_llm_parses_structured_output_and_usage():
    resp = SimpleNamespace(
        output_parsed=Answer(answer="ok"),
        model="gpt-6-luna",
        usage=SimpleNamespace(input_tokens=120, output_tokens=8),
    )
    fake = FakeResponses(result=resp)
    llm = OpenAILLM(model="gpt-6-luna", client=SimpleNamespace(responses=fake))
    r = llm.complete(system="S", user="U", schema=Answer, timeout=30)
    assert (r.output.answer, r.prompt_tokens, r.completion_tokens) == ("ok", 120, 8)
    assert fake.kwargs["text_format"] is Answer and fake.kwargs["timeout"] == 30


def test_openai_llm_timeout_and_bad_output():
    timeout = openai.APITimeoutError(request=None)
    llm = OpenAILLM(client=SimpleNamespace(responses=FakeResponses(fail=timeout)))
    with pytest.raises(LLMTimeout):
        llm.complete(system="", user="", schema=Answer)
    bad = SimpleNamespace(output_parsed=None, usage=None)
    llm = OpenAILLM(client=SimpleNamespace(responses=FakeResponses(result=bad)))
    with pytest.raises(LLMError):
        llm.complete(system="", user="", schema=Answer)


# ---------- Boundary: rag-core must stay reusable ----------

def test_rag_core_does_not_know_the_app():
    src = Path(__file__).resolve().parents[1] / "rag_core"
    forbidden = re.compile(r"^\s*(from|import)\s+(fastapi|app)\b", re.MULTILINE)
    offenders = [p.name for p in src.rglob("*.py") if forbidden.search(p.read_text())]
    assert offenders == []

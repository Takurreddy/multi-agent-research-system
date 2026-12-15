"""Unit tests for spec 001-citation-verification.

Network and LLM calls are mocked; langchain/tavily imports are stubbed so no
API keys or heavy dependencies are needed.
"""
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _stub_modules():
    langchain = types.ModuleType("langchain")
    langchain_tools = types.ModuleType("langchain.tools")
    langchain_tools.tool = lambda fn: fn  # identity decorator
    langchain.tools = langchain_tools
    sys.modules.setdefault("langchain", langchain)
    sys.modules.setdefault("langchain.tools", langchain_tools)

    tavily = types.ModuleType("tavily")
    tavily.TavilyClient = MagicMock(return_value=MagicMock())
    sys.modules.setdefault("tavily", tavily)

    # agents.py imports: stub the LLM so no Azure keys are needed.
    langchain_agents = types.ModuleType("langchain.agents")
    langchain_agents.create_agent = MagicMock()
    sys.modules.setdefault("langchain.agents", langchain_agents)

    langchain_openai = types.ModuleType("langchain_openai")
    langchain_openai.AzureChatOpenAI = MagicMock(return_value=MagicMock())
    sys.modules.setdefault("langchain_openai", langchain_openai)

    core = types.ModuleType("langchain_core")
    prompts = types.ModuleType("langchain_core.prompts")

    class FakePrompt:
        def __init__(self, messages):
            self.messages = messages

        @classmethod
        def from_messages(cls, messages):
            return cls(messages)

        def __or__(self, other):
            return MagicMock()

    prompts.ChatPromptTemplate = FakePrompt
    parsers = types.ModuleType("langchain_core.output_parsers")
    parsers.StrOutputParser = MagicMock(return_value=MagicMock())
    sys.modules.setdefault("langchain_core", core)
    sys.modules.setdefault("langchain_core.prompts", prompts)
    sys.modules.setdefault("langchain_core.output_parsers", parsers)


_stub_modules()

import pipeline  # noqa: E402
import tools  # noqa: E402


@pytest.fixture(autouse=True)
def clean_ledger():
    tools.reset_scrape_ledger()
    yield
    tools.reset_scrape_ledger()


def _response(text="<html><body><p>Hello world</p></body></html>", status=200):
    resp = MagicMock()
    resp.text = text
    if status >= 400:
        resp.raise_for_status.side_effect = requests.HTTPError(f"{status} error")
    else:
        resp.raise_for_status.return_value = None
    return resp


# --- T002: scrape ledger -------------------------------------------------

def test_scrape_success_recorded():
    with patch.object(tools.requests, "get", return_value=_response()):
        assert "Hello world" in tools.scrape_url("https://example.com/a")
    assert tools.get_scrape_ledger() == [
        {"url": "https://example.com/a", "success": True, "error": None}
    ]
    assert tools.get_scraped_urls() == ["https://example.com/a"]


def test_scrape_http_error_recorded():
    with patch.object(tools.requests, "get", return_value=_response(status=404)):
        result = tools.scrape_url("https://example.com/missing")
    assert result.startswith("Could not scrape URL")
    ledger = tools.get_scrape_ledger()
    assert ledger[0]["success"] is False
    assert "404" in ledger[0]["error"]
    assert tools.get_scraped_urls() == []


def test_scrape_timeout_recorded():
    with patch.object(
        tools.requests, "get", side_effect=requests.Timeout("timed out")
    ):
        result = tools.scrape_url("https://example.com/slow")
    assert "timed out" in result
    assert tools.get_scrape_ledger()[0]["success"] is False


def test_ledger_reset_and_dedup():
    with patch.object(tools.requests, "get", return_value=_response()):
        tools.scrape_url("https://example.com/a")
        tools.scrape_url("https://example.com/a")
    assert tools.get_scraped_urls() == ["https://example.com/a"]
    tools.reset_scrape_ledger()
    assert tools.get_scrape_ledger() == []


# --- T003/T006: extraction, normalisation, verification ------------------

def test_normalize_url():
    assert pipeline.normalize_url("HTTPS://www.Example.com/a/") == \
        "https://example.com/a"
    assert pipeline.normalize_url("https://example.com:443/a#frag") == \
        "https://example.com/a"
    assert pipeline.normalize_url("(https://example.com/a).") == \
        "https://example.com/a"


def test_extract_citations_markdown_and_bare():
    report = (
        "See [the study](https://example.com/study) and "
        "https://other.org/page, plus [again](https://www.example.com/study/)."
    )
    assert pipeline.extract_citations(report) == [
        "https://example.com/study",
        "https://other.org/page",
    ]


def test_verify_citations_verified_unverified_same_domain():
    report = (
        "Sources: https://example.com/study "
        "https://example.com/not-scraped https://invented.net/x"
    )
    citations = pipeline.verify_citations(report, ["https://www.example.com/study/"])
    assert citations == [
        {"url": "https://example.com/study", "status": "verified", "match": "exact"},
        {"url": "https://example.com/not-scraped", "status": "unverified",
         "match": "same_domain"},
        {"url": "https://invented.net/x", "status": "unverified", "match": "none"},
    ]
    summary = pipeline.format_citation_summary(citations)
    assert "✅ Verified: https://example.com/study" in summary
    assert "⚠️ Unverified: https://invented.net/x" in summary


# --- T004/T005/T006: pipeline integration with mocked agents -------------

class _Msg:
    def __init__(self, content):
        self.content = content


def _agent(content, side_effect=None):
    agent = MagicMock()

    def invoke(payload):
        if side_effect:
            side_effect()
        return {"messages": [_Msg(content)]}

    agent.invoke.side_effect = invoke
    return agent


def test_pipeline_happy_path_verifies_citations():
    def scrape_ok():
        with patch.object(tools.requests, "get", return_value=_response()):
            tools.scrape_url("https://example.com/study")

    writer = MagicMock()
    writer.invoke.return_value = "Report. Sources: https://example.com/study https://fake.net/y"
    critic = MagicMock()
    critic.invoke.return_value = "Score: 7/10\n\nUntraced claims:\n- claim from fake.net"

    with patch.object(pipeline, "build_search_agent",
                      return_value=_agent("Title: S\nURL: https://example.com/study")), \
         patch.object(pipeline, "build_reader_agent",
                      return_value=_agent("scraped text", side_effect=scrape_ok)), \
         patch.object(pipeline, "writer_chain", writer), \
         patch.object(pipeline, "critic_chain", critic):
        state = pipeline.run_research_pipeline("topic")

    assert state["scraped_urls"] == ["https://example.com/study"]
    assert state["citations"][0]["status"] == "verified"
    assert state["citations"][1]["status"] == "unverified"
    # Critic received the verified source list (FR-003).
    critic_payload = critic.invoke.call_args[0][0]
    assert "https://example.com/study" in critic_payload["verified_sources"]


def test_pipeline_all_scrapes_failed_partial_report():
    def scrape_fail():
        with patch.object(tools.requests, "get",
                          side_effect=requests.Timeout("timed out")):
            tools.scrape_url("https://example.com/study")

    writer = MagicMock()
    critic = MagicMock()
    with patch.object(pipeline, "build_search_agent",
                      return_value=_agent("Snippet about topic")), \
         patch.object(pipeline, "build_reader_agent",
                      return_value=_agent("Could not scrape", side_effect=scrape_fail)), \
         patch.object(pipeline, "writer_chain", writer), \
         patch.object(pipeline, "critic_chain", critic):
        state = pipeline.run_research_pipeline("topic")

    writer.invoke.assert_not_called()
    critic.invoke.assert_not_called()
    assert state["citations"] == []
    assert state["scraped_urls"] == []
    assert "Scraping failed for every source" in state["report"]
    assert "Snippet about topic" in state["report"]
    assert "Untraced claims" in state["feedback"]


def test_critic_prompt_asks_for_untraced_claims():
    import agents
    text = " ".join(msg for _, msg in agents.critic_prompt.messages)
    assert "{verified_sources}" in text
    assert "Untraced claims" in text

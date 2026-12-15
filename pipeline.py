import re
from urllib.parse import urlparse, urlunparse

from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain
from tools import get_scrape_ledger, get_scraped_urls, reset_scrape_ledger

_URL_RE = re.compile(r"https?://[^\s<>\[\]()\"']+")
_TRAILING_PUNCT = ".,;:!?\"'"


def normalize_url(url: str) -> str:
    """Normalise a URL for comparison: lowercase scheme/host, drop a leading
    ``www.``, default ports, fragments and trailing slash/punctuation."""
    url = url.strip().lstrip("([{<\"'").rstrip(_TRAILING_PUNCT)
    # Drop closing brackets that markdown/prose added around the URL.
    pairs = {")": "(", "]": "[", "}": "{"}
    while url and url[-1] in pairs and url.count(url[-1]) > url.count(pairs[url[-1]]):
        url = url[:-1].rstrip(_TRAILING_PUNCT)
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    port = parsed.port
    if (parsed.scheme == "http" and port == 80) or (
        parsed.scheme == "https" and port == 443
    ):
        port = None
    netloc = host if port is None else f"{host}:{port}"
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (parsed.scheme.lower(), netloc, path, "", parsed.query, "")
    )


def extract_citations(report: str) -> list:
    """URLs cited in a markdown report, deduplicated, in order of appearance.
    Handles bare URLs and markdown links like ``[title](https://…)``."""
    seen = set()
    citations = []
    for match in _URL_RE.findall(report or ""):
        url = match.rstrip(_TRAILING_PUNCT)
        while url and url[-1] in ")]}":
            url = url[:-1].rstrip(_TRAILING_PUNCT)
        key = normalize_url(url)
        if key not in seen:
            seen.add(key)
            citations.append(url)
    return citations


def verify_citations(report: str, scraped_urls: list) -> list:
    """Mark each cited URL verified (actually scraped) or unverified.

    Returns ``[{"url": ..., "status": "verified"|"unverified",
    "match": "exact"|"same_domain"|"none"}]``. A same-domain citation that
    was not itself scraped stays unverified, with the weaker match noted.
    """
    scraped_normalized = {normalize_url(u) for u in scraped_urls}
    scraped_hosts = {
        urlparse(normalize_url(u)).hostname for u in scraped_urls
    }
    citations = []
    for url in extract_citations(report):
        normalized = normalize_url(url)
        if normalized in scraped_normalized:
            status, match = "verified", "exact"
        elif urlparse(normalized).hostname in scraped_hosts:
            status, match = "unverified", "same_domain"
        else:
            status, match = "unverified", "none"
        citations.append({"url": url, "status": status, "match": match})
    return citations


def format_citation_summary(citations: list) -> str:
    """Plain-text citation summary shared by the CLI and the Streamlit UI."""
    if not citations:
        return "Citations: none found in the report."
    lines = ["Citations:"]
    for citation in citations:
        badge = "✅ Verified" if citation["status"] == "verified" else "⚠️ Unverified"
        note = " (same domain as a scraped source, page itself not scraped)" \
            if citation.get("match") == "same_domain" else ""
        lines.append(f"- {badge}: {citation['url']}{note}")
    return "\n".join(lines)


def all_scrapes_failed(ledger: list) -> bool:
    """True when scraping was attempted and every attempt failed."""
    return bool(ledger) and not any(entry["success"] for entry in ledger)


def partial_report(topic: str, search_results: str, ledger: list) -> str:
    """Failure report for the all-scrapes-failed path (FR-004): states the
    failure, shows the search snippets, invents no citations."""
    attempted = "\n".join(
        f"- {entry['url']} ({entry['error']})" for entry in ledger
    )
    return (
        f"# Research on {topic} — partial result\n\n"
        "Scraping failed for every source, so no full report was generated "
        "and no sources are cited. The search snippets below are unverified.\n\n"
        f"## Failed scrape attempts\n{attempted}\n\n"
        f"## Search snippets (unverified)\n{search_results}"
    )


def run_research_pipeline(topic: str) -> dict:

    reset_scrape_ledger()
    state = {}

    # search agent working
    print("\n" + " =" * 50)
    print("step 1 - search agent is working ...")
    print("=" * 50)

    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })
    state["search_results"] = search_result['messages'][-1].content

    print("\n search result ", state['search_results'])

    # step 2 - reader agent
    print("\n" + " =" * 50)
    print("step 2 - Reader agent is scraping top resources ...")
    print("=" * 50)

    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [("user",
            f"Based on the following search results about '{topic}', "
            f"pick the most relevant URL and scrape it for deeper content.\n\n"
            f"Search Results:\n{state['search_results'][:800]}"
        )]
    })

    state['scraped_content'] = reader_result['messages'][-1].content
    state["scrape_ledger"] = get_scrape_ledger()
    state["scraped_urls"] = get_scraped_urls()

    print("\nscraped content: \n", state['scraped_content'])

    # All scrapes failed: partial report, no writer/critic, no citations.
    if all_scrapes_failed(state["scrape_ledger"]):
        state["report"] = partial_report(
            topic, state["search_results"], state["scrape_ledger"]
        )
        state["citations"] = []
        state["feedback"] = (
            "No critic review: scraping failed for every source, so there is "
            "no sourced report to evaluate.\n\nUntraced claims:\n"
            "- Everything in the search snippets is unverified."
        )
        print("\n" + state["report"])
        print("\n" + format_citation_summary(state["citations"]))
        return state

    # step 3 - writer chain
    print("\n" + " =" * 50)
    print("step 3 - Writer is drafting the report ...")
    print("=" * 50)

    research_combined = (
        f"SEARCH RESULTS : \n {state['search_results']} \n\n"
        f"DETAILED SCRAPED CONTENT : \n {state['scraped_content']}"
    )

    state["report"] = writer_chain.invoke({
        "topic": topic,
        "research": research_combined
    })
    state["citations"] = verify_citations(state["report"], state["scraped_urls"])

    print("\n Final Report\n", state['report'])
    print("\n" + format_citation_summary(state["citations"]))

    # critic report
    print("\n" + " =" * 50)
    print("step 4 - critic is reviewing the report ")
    print("=" * 50)

    verified_sources = "\n".join(
        f"- {url}" for url in state["scraped_urls"]
    ) or "(none — no source was successfully scraped)"
    state["feedback"] = critic_chain.invoke({
        "report": state['report'],
        "verified_sources": verified_sources,
    })

    print("\n critic report \n", state['feedback'])

    return state


if __name__ == "__main__":
    topic = input("\n Enter a research topic : ")
    run_research_pipeline(topic)

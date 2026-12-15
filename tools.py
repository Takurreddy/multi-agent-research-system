from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient
import os
from dotenv import load_dotenv
from rich import print
load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# Per-run scrape ledger (spec 001-citation-verification, FR-001).
# Each entry: {"url": str, "success": bool, "error": str | None}
_scrape_ledger = []


def get_scrape_ledger() -> list:
    """Return a copy of this run's scrape attempts (successes and failures)."""
    return [dict(entry) for entry in _scrape_ledger]


def reset_scrape_ledger() -> None:
    """Clear the ledger. Call at the start of every pipeline run."""
    _scrape_ledger.clear()


def get_scraped_urls() -> list:
    """URLs successfully scraped this run, in order, without duplicates."""
    urls = []
    for entry in _scrape_ledger:
        if entry["success"] and entry["url"] not in urls:
            urls.append(entry["url"])
    return urls


@tool
def web_search(query: str) -> str:
    """Search the web for recent and reliable information on a topic . Returns Titles , URLs and snippets."""
    results = tavily.search(query=query, max_results=5)

    out = []

    for r in results['results']:
        out.append(
            f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['content'][:300]}\n"
        )

    return "\n----\n".join(out)


@tool
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a given URL for deeper reading."""
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)[:3000]
        if not text:
            raise ValueError("page contained no readable text")
        _scrape_ledger.append({"url": url, "success": True, "error": None})
        return text
    except Exception as e:
        _scrape_ledger.append({"url": url, "success": False, "error": str(e)})
        return f"Could not scrape URL: {str(e)}"

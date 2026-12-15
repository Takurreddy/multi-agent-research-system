# Implementation Plan: Citation Verification

**Branch**: `spec-kit-try` | **Date**: 2026-12-15 | **Spec**: [spec.md](./spec.md)

## Summary

Track which URLs the pipeline actually scraped, mark report citations
verified/unverified, and have the critic list untraced claims. Verification
is deterministic URL matching in Python; the LLM critic only judges claims,
it does not decide what was scraped.

## Technical Context

- **Pipeline**: `pipeline.py` — `run_research_pipeline(topic) -> dict`
  (search → reader → writer_chain → critic_chain, state dict)
- **Agents/chains**: `agents.py` — `build_search_agent()`,
  `build_reader_agent()`, `writer_chain`, `critic_chain`
- **Tools**: `tools.py` — `web_search(query)`, `scrape_url(url)`
- **UI**: Streamlit in `app.py`; CLI output from `pipeline.py`
- **Constraints**: Constitution I (sources or it didn't happen), II (agents
  stay specialised), IV (graceful failure). No new API keys or services.

## Design

1. **Scrape ledger** (`tools.py`): `scrape_url` records each attempted URL
   and success/failure in a per-run ledger the pipeline can read and reset.
   Failed scrapes are recorded, not hidden (FR-001, FR-004).
2. **Citation extraction** (`pipeline.py`, new helper): pull URLs from the
   writer's markdown report; normalise (strip trailing punctuation, compare
   exact URL first, same-domain as a separate weaker match).
3. **Verification result** in pipeline state: `citations: [{url, status}]`
   with `verified` / `unverified`, plus `scraped_urls` (FR-002).
4. **Critic prompt** (`agents.py`): pass the verified source list and ask for
   an "Untraced claims" section separate from the score (FR-003).
5. **Display**: Streamlit shows a source list with verified/unverified
   badges; CLI prints the same summary. All-scrapes-failed returns the
   search-snippet summary with an explicit failure message (Story 2).

## Risks

- Writer may reformat URLs; normalisation must handle markdown links.
- Ledger must reset per run so Streamlit reruns don't leak sources.

## Constitution Check

- I. Sources: verification is the feature. Pass.
- II. Specialised agents: ledger in tools, judgement in critic. Pass.
- III. Keys: none added; also remove absolute local paths from README links
  while touching docs. Pass.
- IV. Graceful failure: partial report path specified. Pass.
- V. Small change: one branch, spec → plan → tasks before code. Pass.

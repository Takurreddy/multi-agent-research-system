# Tasks: Citation Verification

**Input**: [spec.md](./spec.md), [plan.md](./plan.md)

## Phase 1: Scrape ledger

- [ ] T001 Add per-run scrape ledger to `tools.py`: `scrape_url` records
      URL + success/failure; add `get_scrape_ledger()` / `reset_scrape_ledger()`
      (FR-001)
- [ ] T002 Unit tests with mocked requests: success, HTTP error, timeout

## Phase 2: Verification

- [ ] T003 Citation extraction + URL normalisation helper in `pipeline.py`
- [ ] T004 Pipeline state gains `scraped_urls` and `citations`
      (verified/unverified); reset ledger at run start (FR-002)
- [ ] T005 All-scrapes-failed path: snippet summary + explicit failure
      message, no invented citations (FR-004)
- [ ] T006 Tests: verified match, unverified citation, markdown-link URLs,
      all-failed run

## Phase 3: Critic and display

- [ ] T007 Critic prompt in `agents.py` receives verified sources and outputs
      an "Untraced claims" section separate from the score (FR-003)
- [ ] T008 Streamlit source list with verified/unverified badges in `app.py`;
      same summary in CLI output

## Phase 4: Review

- [ ] T009 Replace absolute local file paths in README with relative links
- [ ] T010 Update README output section with citation verification

# Feature Specification: Citation Verification

**Feature Branch**: `spec-kit-try`
**Created**: 2026-12-15
**Status**: Draft — for Takur's review, not yet approved for implementation

## User Scenarios & Testing

### User Story 1 - Trust the report's sources (Priority: P1)

After the pipeline generates a report, the user sees which cited URLs were
actually scraped and which claims the critic could not trace to a source.

**Acceptance Scenarios**:

1. **Given** a generated report, **When** it is displayed, **Then** each
   source link is marked verified (scraped) or unverified.
2. **Given** a claim with no scraped source, **When** the critic runs,
   **Then** the claim is listed under "untraced claims" instead of being
   silently kept.

### User Story 2 - Partial report on failure (Priority: P2)

If scraping fails for every result, the user gets a clear message and the
search snippets summary, not a crash or a fabricated report.

**Acceptance Scenarios**:

1. **Given** all scrapes fail, **When** the pipeline finishes, **Then** the
   output states the failure and contains no invented citations.

## Requirements

- **FR-001**: System MUST record the URLs actually scraped per run.
- **FR-002**: System MUST mark report citations verified or unverified.
- **FR-003**: Critic MUST list untraced claims separately from its score.
- **FR-004**: System MUST NOT fabricate sources when scraping fails.

## Open Questions

- Verify by exact URL match, or also allow same-domain matches?
- Show verification in Streamlit UI only, or also in CLI output?

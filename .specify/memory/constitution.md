# Multi-Agent Research System Constitution

## Core Principles

### I. Sources or it didn't happen
Every factual claim in a generated report must trace to a scraped source URL.
The critic chain flags claims it cannot trace instead of smoothing them over.

### II. Agents stay specialised
Search Agent searches, Reader Agent scrapes, Writer Chain writes, Critic Chain
evaluates. A feature adds a step to the pipeline; it does not merge roles.

### III. Keys stay out of git
Azure OpenAI and Tavily credentials live only in local `.env`. `.env.example`
documents names, never values. No absolute local paths in code or docs.

### IV. Graceful failure
A failed search, scrape or LLM call produces a clear message and a partial
report where possible, never a silent crash or a fabricated source.

### V. Small, reviewable changes
One feature per branch and pull request. Spec, plan and tasks are written
before implementation code.

## Development Workflow

Spec-driven development with Spec Kit: `/speckit-constitution`,
`/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`,
`/speckit-implement`. No implementation starts before the spec is reviewed.

## Governance

This constitution supersedes ad-hoc practices. Amendments are documented in
the pull request that changes it.

**Version**: 1.0.0 | **Ratified**: 2026-12-15 | **Last Amended**: 2026-12-15

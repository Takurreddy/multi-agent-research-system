<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0D1117,50:6366F1,100:00FFFF&height=200&section=header&text=Multi-Agent%20Research%20System&fontSize=38&fontColor=ffffff&animation=fadeIn&fontAlignY=36&desc=Search%20%E2%80%A2%20Read%20%E2%80%A2%20Write%20%E2%80%A2%20Critique%20%E2%80%94%20with%20verified%20citations&descAlignY=58&descSize=16" width="100%" alt="Multi-Agent Research System" />

**An automated research pipeline where specialised AI agents search the web, scrape sources, write a structured report, and critique it — and every citation is checked against what was actually scraped.**

<br/>

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-0078D4?style=for-the-badge&logo=microsoftazure&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Tavily](https://img.shields.io/badge/Tavily%20Search-6366F1?style=for-the-badge&logoColor=white)

[Getting Started](#-getting-started) · [Usage](#-usage) · [Architecture](#-architecture) · [Citation Verification](#-citation-verification) · [Roadmap](#-roadmap)

</div>

---

## 📑 Table of Contents

- [About the Project](#-about-the-project)
- [Features](#-features)
- [Architecture](#-architecture)
- [Citation Verification](#-citation-verification)
- [Tech Stack](#-tech-stack)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
- [Usage](#-usage)
  - [Streamlit Web UI](#streamlit-web-ui)
  - [Command Line](#command-line)
- [Project Structure](#-project-structure)
- [Testing](#-testing)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [Acknowledgements](#-acknowledgements)

---

## 🔎 About the Project

Manual research is inefficient and fragmented: querying search engines, browsing multiple URLs, filtering out advertisements and scripts, synthesising information into a coherent report, and critically reviewing the text for omissions and factual consistency.

This project orchestrates specialised AI agents and LLM chains into a synchronous, automated pipeline that executes these steps sequentially and presents a polished, peer-reviewed markdown report. Its guiding rule: **sources or it didn't happen** — citations are verified against the pages actually scraped during the run, and claims that don't trace to a verified source are called out explicitly instead of being dressed up as sourced.

## ✨ Features

- 🔍 **Search Agent** — tool-using agent that queries the [Tavily Search API](https://tavily.com/) for recent, reliable sources (top 5 results with titles, URLs and snippets).
- 📄 **Reader Agent** — picks the most relevant URL and scrapes clean, readable text with BeautifulSoup (scripts, styles, nav and footer stripped; capped at 3000 characters).
- ✍️ **Writer Chain** — synthesises search results + scraped content into a structured report: Introduction, Key Findings (minimum 3 points), Conclusion, and Sources copied exactly from the gathered research — it is instructed never to invent a source or URL.
- 🧐 **Critic Chain** — scores the report out of 10, lists strengths and areas to improve, gives a one-line verdict, and includes a separate **"Untraced claims"** section for claims not supported by a verified (scraped) source.
- ✅ **Citation verification** — every URL cited in the report is checked against the run's scrape ledger and badged ✅ Verified or ⚠️ Unverified in both the Streamlit UI and CLI output.
- 🛟 **Honest failure mode** — if scraping fails for every source, the pipeline returns a partial report with the search snippets and an explicit failure message instead of inventing citations.
- 🖥️ **Two interfaces** — a Streamlit web UI (glassmorphic dark theme with per-step progress tracking, expandable raw outputs, and report download) and a terminal CLI.
- 📐 **Spec-driven development** — built with [GitHub Spec Kit](https://github.com/github/spec-kit); the citation-verification feature lives in [`specs/001-citation-verification/`](specs/001-citation-verification/) (spec, plan, tasks).

## 🏗️ Architecture

Two autonomous, tool-using agents and two structured LLM chains cooperate in sequence:

```mermaid
graph TD
    A[User Prompt / Topic] --> B[🔍 Search Agent]
    B -->|web_search tool| C[Tavily Search API]
    C -->|Top 5 snippets & URLs| B
    B -->|Search results| D[📄 Reader Agent]
    D -->|scrape_url tool| E[Web Scraper · BeautifulSoup]
    E -->|Clean extracted text| D
    E -.->|every attempt recorded| L[(Scrape Ledger)]
    D -->|Scraped content| F[✍️ Writer Chain]
    F -->|Draft report markdown| V{Citation Verification}
    L --> V
    V -->|✅ Verified / ⚠️ Unverified badges| G[🧐 Critic Chain]
    G -->|Score · strengths · untraced claims · verdict| H[Streamlit UI / CLI Output]
    L -.->|all scrapes failed| P[Partial report<br/>snippets only, no invented citations]
```

### Core Components

| Component | Where | What it does |
|---|---|---|
| **Search Agent** | `build_search_agent()` in [`agents.py`](agents.py), `web_search` in [`tools.py`](tools.py) | Gathers structured snippets and URLs via Tavily |
| **Reader Agent** | `build_reader_agent()` in [`agents.py`](agents.py), `scrape_url` in [`tools.py`](tools.py) | Scrapes the most promising URL; every attempt (success or failure) is recorded in the scrape ledger |
| **Writer Chain** | `writer_chain` in [`agents.py`](agents.py) | Compiles search + scraped content into a structured markdown report, citing only gathered URLs |
| **Critic Chain** | `critic_chain` in [`agents.py`](agents.py) | Evaluates the report (0–10), receives the verified-source list, and lists untraced claims separately |
| **Pipeline** | `run_research_pipeline()` in [`pipeline.py`](pipeline.py) | Orchestrates search → scrape → write → verify → critique, including the all-scrapes-failed partial-report path |
| **Web UI** | [`app.py`](app.py) | Streamlit dashboard mirroring the same pipeline with live step tracking |

### Workflow

1. **Query & Search** — the Search Agent executes `web_search` and returns relevant URLs and snippets.
2. **Scraping** — the Reader Agent reviews the search payload, chooses the single most promising URL, fetches it via `scrape_url`, and formats clean textual context. Each scrape attempt is written to the ledger.
3. **Synthesis** — the Writer Chain takes the topic, snippets and scraped content, and drafts the markdown report.
4. **Verification** — cited URLs are extracted from the report and checked against the ledger (see below).
5. **Critique** — the Critic Chain reviews the report against the verified sources and issues its evaluation.

## ✅ Citation Verification

Added via Spec Kit feature [`001-citation-verification`](specs/001-citation-verification/spec.md):

- **Scrape ledger** — `tools.py` records every scrape attempt for the run (`{url, success, error}`), reset at the start of each run; empty pages and HTTP errors count as failures.
- **Verified / Unverified badges** — a citation is ✅ Verified only on an exact (normalised) URL match with a successfully scraped page. A citation from the same domain as a scraped source, but not itself scraped, stays ⚠️ Unverified with that weaker match noted. Shown in the Streamlit **Sources** section and printed in CLI output.
- **Untraced claims** — the critic receives the verified-source list and must list claims that don't trace to one in a dedicated section, separate from the score.
- **Partial report** — if scrapes were attempted and *all* failed, the writer and critic are skipped; you get the failure list plus the raw search snippets, clearly marked unverified, with no citations invented. (If the reader never attempts a scrape, citations are simply unverified.)

## 🛠️ Tech Stack

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=flat-square&logo=langchain&logoColor=white)
![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup4-4B8BBE?style=flat-square&logo=python&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)

| Layer | Technology |
|---|---|
| Language | Python 3.8+ |
| Agent orchestration | [LangChain](https://github.com/langchain-ai/langchain) / LangChain Core / LangChain Community |
| LLM provider | Azure OpenAI Service via `langchain-openai` (temperature 0) |
| Web search | [Tavily Search API](https://tavily.com/) (`tavily-python`) |
| Scraping & parsing | BeautifulSoup4, Requests, LXML |
| Web UI | Streamlit (custom glassmorphic dark theme, progress state tracking) |
| Environment management | python-dotenv |
| Tests | pytest (network/LLM calls mocked — no real API keys needed) |

Full dependency list: [`requirements.txt`](requirements.txt).

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- An **Azure OpenAI** resource with a chat model deployment (e.g. `gpt-4o`)
- A **Tavily API key** for web search

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Takurreddy/multi-agent-research-system.git
   cd multi-agent-research-system
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Configuration

Create a `.env` file in the project root, based on [`.env.example`](.env.example):

```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_azure_openai_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name_here
AZURE_OPENAI_API_VERSION=2024-08-01-preview

# Tavily — for latest information fetching / web search
TAVILY_API_KEY=your_tavily_api_key_here
```

| Variable | Description |
|---|---|
| `AZURE_OPENAI_API_KEY` | Azure OpenAI subscription key |
| `AZURE_OPENAI_ENDPOINT` | Endpoint URL, e.g. `https://<your-resource>.openai.azure.com/` |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | Name of your Azure deployment, e.g. `gpt-4o` |
| `AZURE_OPENAI_API_VERSION` | API version to target, e.g. `2024-08-01-preview` |
| `TAVILY_API_KEY` | Tavily API key for web search execution |

> 🔐 Never commit your `.env` — it is already covered by [`.gitignore`](.gitignore).

## 💻 Usage

### Streamlit Web UI

Launch the interactive dashboard:

```bash
streamlit run app.py
```

Then open `http://localhost:8501`, enter a research topic (e.g. `"CRISPR gene editing breakthroughs"`), and click **⚡ Run Research Pipeline**. You'll see each agent step progress live, then the final report, a **Sources** section with ✅/⚠️ citation badges, the critic review, expandable raw search/scraped outputs, and a download button for the report.

### Command Line

Run the pipeline directly in your terminal:

```bash
python pipeline.py
```

Enter the topic when prompted. The CLI prints each step, the final report, the citation summary, and the critic report.

### Output

- **Final research report** (markdown): Introduction · Key Findings (at least 3 detailed sections) · Conclusion · Sources (URLs copied exactly from the gathered research)
- **Citation summary**: each cited URL badged ✅ Verified (actually scraped) or ⚠️ Unverified, with same-domain matches noted
- **Critic report**: numerical score, strengths, areas to improve, **Untraced claims**, and a one-line verdict
- **Partial report** (only when every scrape fails): failed attempts + unverified search snippets, no invented citations

## 📁 Project Structure

```text
multi-agent-research-system/
├── agents.py            # Search/Reader agents + Writer/Critic chains (Azure OpenAI)
├── tools.py             # web_search (Tavily) & scrape_url (BS4) tools + scrape ledger
├── pipeline.py          # Orchestration, citation extraction/verification, CLI entry point
├── app.py               # Streamlit web UI
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template (copy to .env)
├── specs/
│   └── 001-citation-verification/
│       ├── spec.md      # Feature specification (Spec Kit)
│       ├── plan.md      # Implementation plan
│       └── tasks.md     # Task breakdown
└── tests/
    └── test_citation_verification.py
```

## 🧪 Testing

Citation-verification tests cover the scrape ledger, URL normalisation, citation extraction, verified/unverified/same-domain matching, the happy-path pipeline, the all-scrapes-failed partial report, and the critic's untraced-claims prompt. Network and LLM calls are mocked, so no API keys are needed:

```bash
python -m pytest tests/ -q
```

## 🗺️ Roadmap

- [x] Search + Reader agents with Tavily and BeautifulSoup
- [x] Writer and Critic chains with structured markdown reports
- [x] Streamlit UI with step tracking and report download
- [x] Citation verification: scrape ledger, verified/unverified badges, untraced claims, partial-report failure mode
- [ ] Scrape multiple top sources per run instead of a single URL
- [ ] Export reports to PDF
- [ ] Support additional LLM providers alongside Azure OpenAI

## 🤝 Contributing

Contributions are welcome! This project follows a spec-first workflow with [GitHub Spec Kit](https://github.com/github/spec-kit) — new features start as a spec under `specs/` before code.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m "Add amazing feature"`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please keep changes small and reviewable, add tests for new behaviour, and never commit API keys.

## 🙏 Acknowledgements

- [LangChain](https://github.com/langchain-ai/langchain) — agent orchestration
- [Tavily](https://tavily.com/) — web search API
- [Streamlit](https://streamlit.io/) — web UI
- [GitHub Spec Kit](https://github.com/github/spec-kit) — spec-driven development workflow
- [Best-README-Template](https://github.com/othneildrew/Best-README-Template) — README structure inspiration

<div align="center">

**Built by [Mukku Takur Reddy](https://github.com/Takurreddy)** · [Portfolio](https://portfolio-takurreddy.vercel.app/)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:00FFFF,50:6366F1,100:0D1117&height=90&section=footer" width="100%" alt="" />

</div>

# Multi-Agent Research System

An automated, cooperative multi-agent research pipeline designed to search the web, scrape relevant resources, synthesize structured reports, and evaluate outputs using LLMs and agentic workflows.

---

## 1. Problem Statement
Manual research is inefficient and fragmented. It requires querying search engines, browsing multiple URLs, filtering out extraneous advertisements/scripts, synthesizing information into a coherent report, and critically reviewing the text for omissions and factual consistency. 

This project solves this by orchestrating specialized AI agents and LLM chains into a synchronous, automated pipeline to execute these steps sequentially and present a polished, peer-reviewed markdown report.

---

## 2. Tech Stack
- **Language**: Python 3.8+
- **Agent Orchestration**: [LangChain](https://github.com/langchain-ai/langchain) / LangChain Core / LangChain Community
- **LLM Provider**: Azure OpenAI Service via [langchain-openai](requirements.txt) (enterprise-grade low latency, high context windows)
- **Web Search**: [Tavily Search API](https://tavily.com/)
- **Scraping & Parsing**: BeautifulSoup4 (BS4), Requests, LXML
- **Web UI**: Streamlit (featuring a custom glassmorphic dark-theme UI with progress state tracking)
- **Environment Management**: Python-dotenv

---

## 3. Solution Architecture
The system consists of two autonomous, tool-using agents and two structured LLM chains cooperating in a pipeline.

```mermaid
graph TD
    A[User Prompt/Topic] --> B[Search Agent]
    B -->|web_search tool| C[Tavily Search API]
    C -->|Top 5 Snippets & URLs| B
    B -->|Search Results| D[Reader Agent]
    D -->|scrape_url tool| E[Web Scraper BS4]
    E -->|Clean Extracted Text| D
    D -->|Scraped Web Content| F[Writer Chain]
    F -->|Draft Report Markdown| G[Critic Chain]
    G -->|Evaluation & Feedback| H[Streamlit UI / CLI Output]
```

### Core Components
1. **Search Agent**: Built using [build_search_agent()](agents.py) with the custom [web_search](tools.py) tool to gather structured snippets and URLs.
2. **Reader Agent**: Built using [build_reader_agent()](agents.py) with the custom [scrape_url](tools.py) tool to extract readable text (excluding `<script>`, `<style>`, `<nav>`, `<footer/>` tags) limited to 3000 characters.
3. **Writer Chain**: Defined as [writer_chain](agents.py). It compiles combined search results and scraped content into a professional, structured markdown document.
4. **Critic Chain**: Defined as [critic_chain](agents.py). It evaluates the generated report on a scale of 0-10, highlights strengths, details areas to improve, and provides a final verdict.

---

## 4. Input & Output

### Input
- **API Keys & Endpoints**:
  - `AZURE_OPENAI_API_KEY`: Azure OpenAI subscription key.
  - `AZURE_OPENAI_ENDPOINT`: Endpoint URL (e.g. `https://<your-resource>.openai.azure.com/`).
  - `AZURE_OPENAI_DEPLOYMENT_NAME`: The name of your Azure deployment (e.g. `gpt-4o`).
  - `AZURE_OPENAI_API_VERSION`: API version to target (e.g. `2024-08-01-preview`).
  - `TAVILY_API_KEY`: For web search execution.
- **User Query**: A research topic string (e.g., `"CRISPR gene editing breakthroughs"`).

### Output
- **Raw Web Results**: Search snippets and scraped raw text from target websites.
- **Final Research Report**: Rendered markdown containing:
  - Introduction
  - Key Findings (at least 3 detailed sections)
  - Conclusion
  - Linked Sources (validated URLs)
- **Citation Verification**: Every URL cited in the report is checked against
  the scrape ledger for that run and marked ✅ Verified (actually scraped) or
  ⚠️ Unverified (not scraped; same-domain matches are noted). Shown in the
  Streamlit UI and printed in CLI output. If scraping fails for every source,
  the pipeline returns a partial report with the search snippets and an
  explicit failure message instead of inventing citations.
- **Critic Report**: Quality assessment showing numerical score, strengths,
  critique points, and an "Untraced claims" section listing claims that do not
  trace to a verified (scraped) source.

---

## 5. Workflow Execution
The pipeline ([run_research_pipeline](pipeline.py)) operates as follows:

1. **Query & Search**: The **Search Agent** executes `web_search` and outputs a collection of relevant URLs and text snippets.
2. **Scraping**: The **Reader Agent** reviews the search payload, chooses the single most promising URL, fetches it via `scrape_url`, and formats clean textual context.
3. **Synthesis**: The **Writer Chain** accepts the raw search query, snippets, and scraped content, then synthesizes a markdown draft.
4. **Critique**: The **Critic Chain** parses the drafted markdown, checks for issues, and issues an evaluation summary.

---

## 6. Setup Guide

### Prerequisites
- Python 3.8 or higher installed on your system.

### Installation Steps

1. **Clone & Navigate to Project Directory**:
   ```bash
   cd multi-agent-research-system
   ```

2. **Initialize and Activate Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables**:
   Create a [.env](.env) file in the root directory (based on [.env.example](.env.example)):
   ```env
   TAVILY_API_KEY=your_tavily_api_key_here

   # Azure OpenAI Configuration
   AZURE_OPENAI_API_KEY=your_azure_openai_key_here
   AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
   AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name_here
   AZURE_OPENAI_API_VERSION=2024-08-01-preview
   ```

### Running the Application

- **CLI Mode**: Run the pipeline directly in your terminal:
  ```bash
  python pipeline.py
  ```
  *(Enter the topic when prompted by [pipeline.py](pipeline.py))*

- **Web UI Mode**: Launch the Streamlit application for an interactive dashboard:
  ```bash
  streamlit run app.py
  ```
  *(Access the frontend in your browser at `http://localhost:8501` to use [app.py](app.py))*

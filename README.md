# Talent Market Scout Agent

**An AI-powered, human-in-the-loop hiring market research agent built with LangGraph, LangChain, Gemini, and the Adzuna Jobs API.**

Talent Market Scout helps recruiters and hiring teams understand the job market for a particular role and location. It collects real job postings, handles ambiguous hiring requests through human clarification, broadens searches when results are insufficient, and generates evidence-backed market reports.

## Key Features

- **Natural-language hiring intake:** Collects job role, location, seniority, work mode, currency, target postings, and date range.
- **Human-in-the-loop clarification:** Detects ambiguous job titles and pauses execution using LangGraph `interrupt()` until the user provides clarification.
- **LLM-driven job discovery:** Uses Gemini with LangChain tool calling to search real job postings through Adzuna.
- **Search broadening:** Tries related job title variations when the initial results are insufficient, with a configurable retry limit.
- **Job deduplication:** Removes duplicate postings before analysis.
- **Market analysis:** Aggregates employer counts, posting recency, salary disclosure, and frequently mentioned skills.
- **Evidence-backed reports:** Produces structured JSON and readable Markdown reports.
- **Execution traceability:** Records clarification questions, answers, search attempts, API calls, assumptions, and errors.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Agent orchestration | LangGraph |
| LLM framework | LangChain |
| Language model | Google Gemini |
| Job data source | Adzuna Jobs API |
| Data validation | Pydantic |
| API requests | HTTPX |
| Environment configuration | python-dotenv |
| Checkpointing | LangGraph MemorySaver |

## Architecture

```text
User Hiring Request
        |
        v
Request Validation
        |
        v
Ambiguity Detection
        |
   +----+----+
   |         |
 Clear    Clarification
   |         |
   |    Human Response
   |         |
   +----+----+
        |
        v
    Search Planning
        |
        v
  LLM Job Discovery
        |
        v
    Adzuna API
        |
        v
   Job Deduplication
        |
        v
  Sufficiency Check
        |
   +----+----+
   |         |
 Enough    Insufficient
   |         |
   |     Broaden Search
   |         |
   |      Retry Search
   |         |
   +----+----+
        |
        v
  Market Analysis
        |
        v
  Market Brief Generation
        |
        v
 JSON + Markdown Reports
```

## Project Structure

```text
talent-market/
│
├── app/
│   ├── agent/
│   │   ├── state.py
│   │   ├── nodes.py
│   │   ├── routing.py
│   │   ├── graph.py
│   │   ├── llm.py
│   │   ├── job_discovery.py
│   │   ├── discovery_nodes.py
│   │   ├── analysis_nodes.py
│   │   └── report_nodes.py
│   │
│   ├── schemas/
│   │   ├── request.py
│   │   ├── search.py
│   │   ├── job.py
│   │   └── market_brief.py
│   │
│   ├── tools/
│   │   └── jobs_api.py
│   │
│   ├── services/
│   │   ├── job_search.py
│   │   ├── market_analysis.py
│   │   ├── report_generator.py
│   │   └── deduplication.py
│   │
│   └── main.py
│
├── samples/
│   ├── clear_request/
│   │   ├── request.json
│   │   ├── market_brief.json
│   │   ├── market_brief.md
│   │   └── run_details.md
│   │
│   └── ambiguous_request/
│       ├── request.json
│       ├── market_brief.json
│       ├── market_brief.md
│       └── run_details.md
│
├── outputs/
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd talent-market
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
ADZUNA_COUNTRY=in

GOOGLE_API_KEY=your_google_api_key
GOOGLE_MODEL=gemini-3.5-flash-lite
```

Obtain credentials from:

- Adzuna API: https://developer.adzuna.com/
- Google AI Studio: https://aistudio.google.com/

Never commit your `.env` file or expose API credentials.

### 5. Run the application

```bash
python -m app.main
```

Follow the interactive prompts to submit a hiring research request.

## Example Scenarios

### Scenario 1: Clear Request

Input:
- Role: Python Developer
- Location: Delhi
- Seniority: Entry-level
- Work mode: Remote
- Target: 15 postings
- Date range: 30 days

Observed execution:
- 15 unique postings collected
- 13 employers identified
- 1 search attempt
- 3 API tool calls

### Scenario 2: Ambiguous Request

Initial role: Engineer

The agent identifies ambiguity and asks:

"Which engineering or professional specialization are you hiring for?"

Human clarification: Software Developer

Observed execution:
- 28 unique postings collected
- 23 employers identified
- 3 search attempts
- 8 API tool calls

The requested target was 40 postings. The agent proceeded with the available results after exhausting its search attempts.

Detailed sample inputs and generated reports are available in the `samples/` directory.

## Output Reports

Each execution generates two files in `outputs/`:

- **JSON:** Structured market metrics, insights, recommendations, and execution metadata.
- **Markdown:** Human-readable market research brief.

Reports include:
- Total unique job postings
- Employer distribution
- Posting recency
- Salary disclosure rate
- Salary statistics when comparable data is available
- Frequently mentioned skills
- Hiring outlook and reasoning
- Recommendations
- Search and clarification execution details

## Design Considerations and Limitations

- Job data is retrieved through the configured Adzuna country endpoint. The configured country must match the location being researched.
- Seniority and work mode are considered during search planning, but the Adzuna integration does not guarantee structured filtering for these criteria.
- Salary statistics are calculated only when salary values, currency, and pay period are comparable. Missing information is not fabricated.
- Search results depend on API availability, coverage, and rate limits.
- When the requested posting target cannot be reached, the agent reports the available unique postings after exhausting its configured retries.
- Checkpointing uses in-memory storage and is intended for the current application session.


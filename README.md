# DevLens

[![CI/CD](https://github.com/Ahmad3752/DevLens/actions/workflows/ci-cd.yml/badge.svg?branch=main)](https://github.com/Ahmad3752/DevLens/actions/workflows/ci-cd.yml)

**An AI-powered developer evaluation and profiling system that automatically extracts and scores developer profiles from CVs.**

DevLens uses advanced LLM technology to intelligently parse CVs, extract comprehensive developer profiles, and provide multi-dimensional scoring across various competency areas. Perfect for technical recruiting, talent assessment, and developer profiling workflows.

## Features

- **🎯 Automated CV Parsing**: Extract structured developer information from PDF CVs using intelligent LLM-powered parsing
- **📊 Multi-Module Scoring**: Evaluate developers across multiple dimensions:
  - Technical Skill Match
  - Project & Work Evidence
  - Professional Experience
  - Engineering Practices
  - Role-Specific Fit
  - Education & Certifications
  - Research & Publications (AI/ML and Data Science roles only)
  - CV Quality & Communication
- **🔍 Role-Based Evaluation**: Tailor assessments for different developer roles (e.g., Full-Stack, Backend, Frontend, DevOps, etc.)
- **📈 Comprehensive Profiles**: Generate detailed developer profiles with structured data extraction
- **🔄 Pipeline Status Tracking**: Monitor CV processing progress through extraction and scoring phases
- **⚡ Powered by LangGraph**: Uses LangGraph workflows for robust, multi-step evaluation pipelines
- **🤖 Multiple LLM Providers**: OpenRouter and AWS Bedrock, with rule-based scoring when neither is available
- **💼 Relevant Jobs**: Lists active jobs for the selected role from Supabase

## Project Structure

```
DevLens/
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI application entry point
│   │   ├── config.py           # Settings read from the environment
│   │   ├── middleware.py       # Request logging and body size limit
│   │   ├── frontend.py         # Serves the built frontend
│   │   ├── logging_config.py
│   │   ├── constants/roles.py  # Roles, module labels and score weights
│   │   ├── routers/            # API endpoints (candidates, jobs)
│   │   ├── schemas/            # Pydantic models
│   │   └── services/
│   │       ├── pipeline.py     # Runs a CV through extraction, scoring and saving
│   │       ├── pdf_parser.py   # PDF text extraction and limits
│   │       ├── extractor.py    # Profile extraction (LLM with rule-based fallback)
│   │       ├── scoring/        # Scoring modules and the LangGraph workflow
│   │       ├── llm_client.py   # OpenRouter and Bedrock clients
│   │       ├── storage.py      # Uploaded PDFs and JSON files on disk
│   │       ├── jobs.py         # Relevant jobs from Supabase
│   │       ├── score_cache.py  # Redis cache for scores
│   │       └── supabase_scores.py
│   ├── developer/              # Earlier evaluation code, not used by the app
│   ├── tests/
│   ├── check_llm.py            # Manual check, calls the real LLM provider
│   ├── check_jobs_integrations.py  # Manual check, calls the real Supabase and Redis
│   ├── requirements.txt
│   └── requirements-dev.txt    # Adds the linter
├── frontend/
│   └── src/
│       ├── App.jsx             # Upload workspace and report switch
│       ├── api.mjs             # All calls to the backend
│       ├── pipeline.mjs        # Pipeline states and polling
│       ├── format.mjs          # Display formatting
│       ├── workspaceUtils.mjs  # Turns the score response into what the UI shows
│       ├── hooks/
│       ├── components/
│       └── styles/             # index.css imports the rest; order matters
├── stitch/                     # Design mock and notes
├── .env.example                # Every supported environment variable
├── Dockerfile
├── render.yaml
└── run_backend.ps1
```

## Tech Stack

### Backend
- **Framework**: FastAPI (Python)
- **PDF Processing**: PyMuPDF
- **LLM Orchestration**: LangGraph
- **LLM Providers**: OpenRouter and AWS Bedrock
- **Optional services**: Supabase (jobs, saved scores) and Redis (cache)
- **Data Validation**: Pydantic
- **Server**: Uvicorn

### Frontend
- **Framework**: React 19
- **Build Tool**: Vite 7
- **UI Icons**: Lucide React
- **Language**: JavaScript

## Getting Started

### Prerequisites
- Python 3.11
- Node.js 24 (22.13 or later also works)
- An OpenRouter key or AWS Bedrock credentials. Without them, rule-based scoring is used.

### Backend Setup

Run these from the repository root.

1. **Install dependencies**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
   ```

2. **Configure environment variables**: copy `.env.example` to `.env` and fill in what you need.

3. **Start the backend**:
   ```powershell
   .\run_backend.ps1
   ```
   On macOS or Linux, activate the virtual environment and run
   `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` from `backend/`.

The API will be available at `http://127.0.0.1:8000`

### Frontend Setup

1. **Install dependencies**:
   ```bash
   cd frontend
   npm ci
   ```

2. **Start development server**:
   ```bash
   npm run dev
   ```

The application will be available at `http://127.0.0.1:5173`. The development server calls the API at `http://127.0.0.1:8000`; set `VITE_API_URL` to use another address.

After `npm run build`, the backend also serves the frontend itself at `http://127.0.0.1:8000`.

## Deployment on Render

This repository is configured for a single Render Web Service on the free plan. The service uses Docker so the React frontend is built first, then FastAPI serves both the API and the compiled frontend from the same Render URL.

### Files used by Render

- `render.yaml` - Render Blueprint for a free Docker web service.
- `Dockerfile` - Multi-stage build for `frontend` and `backend`.
- `.dockerignore` - Keeps local secrets, virtualenvs, node modules, and runtime storage out of the Docker build context.

### Required Render environment variables

Set these in the Render Blueprint creation flow or in the Render dashboard:

```env
OPENROUTER_KEY=your_openrouter_api_key
OPENROUTER_MODEL=openai/gpt-4o-mini
OPENROUTER_API_BASE=https://openrouter.ai/api/v1
```

For Supabase-backed jobs and score persistence, also set:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
```

Optional cache:

```env
DEVLENS_REDIS_URL=your_render_key_value_or_redis_url
```

Optional logging controls:

```env
LOG_LEVEL=INFO
LOG_JSON=false
```

If you prefer AWS Bedrock instead of OpenRouter, add the normal AWS credentials and region variables in Render:

```env
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=your_bedrock_model_id
```

### Deploy steps

1. Push this repo to GitHub. Do not commit `.env`.
2. In Render, choose **New > Blueprint** and connect the GitHub repository.
3. Render will detect `render.yaml`; choose the `free` instance type if prompted.
4. Enter the secret environment variable values when Render asks for them.
5. After deploy, open the Render service URL. The API health check is available at `/health`.

Render free web services spin down after idle time and use an ephemeral filesystem. Uploaded PDFs and JSON files stored locally can disappear after restarts, redeploys, or spin-downs, so use Supabase/Redis-backed persistence for anything you need to keep.

### GitHub Actions CI/CD

The repository includes `.github/workflows/ci-cd.yml`.

On every pull request and push to `main`, GitHub Actions runs:

- Backend lint with Ruff
- Backend unit tests
- Frontend lint with ESLint
- Frontend Node tests
- Frontend production build

On pushes to `main`, the workflow triggers Render only after all CI jobs pass. Add this GitHub repository secret:

```env
RENDER_DEPLOY_HOOK=https://api.render.com/deploy/srv-xxxxxxxx?key=xxxxxxxx
```

Because deploys are controlled by GitHub Actions, `render.yaml` sets `autoDeployTrigger: off`.

## API Endpoints

### Health & Debug
- `GET /health` - API health status
- `GET /debug/llm` - LLM provider status

### Candidates & CV Processing
- `GET /roles` - Available evaluation roles
- `POST /candidates/upload/start` - Upload a CV and score it in the background (used by the frontend)
  - Form fields: `file` (PDF), `target_role` (role key, required, for example `ai_ml`)
  - Returns: `candidate_id` and the initial pipeline status
- `POST /candidates/upload` - Upload a CV and wait for the full result
- `GET /candidates/{candidate_id}/status` - Pipeline status; `not_found` when the ID is unknown
- `GET /candidates/{candidate_id}/scores` - Evaluation result
- `GET /candidates/{candidate_id}/jobs` - Relevant jobs for the candidate's role
  - Optional filters: `employment_type`, `experience_level`, `workplace_type`, `limit` (1-100, default 50)

A CV can be up to 10 MB, 50 pages and 200,000 characters of text. It must contain selectable text, because scanned images are not read.

The API has no authentication: anyone who knows a `candidate_id` can read that candidate's status, scores and profile.

## Usage Workflow

1. **Upload CV**: User uploads a PDF CV and selects a target role
2. **Extraction Phase**: Backend parses the PDF and extracts a structured developer profile using an LLM
3. **Scoring Phase**: Multi-module scoring agents evaluate the candidate across different dimensions
4. **Results**: Generate comprehensive score summary with module-level and overall grades
5. **Display**: Frontend presents the developer profile and scores

## Scoring Modules

The system evaluates developers across these modules:
- **Technical Skill Match**: Languages, frameworks and tools relevant to the role
- **Project & Work Evidence**: Relevance, complexity and measurable impact of projects
- **Professional Experience**: Duration, role relevance and progression
- **Engineering Practices**: Testing, version control, deployment and architecture evidence
- **Role-Specific Fit**: Alignment with the selected role
- **Education & Certifications**: Degrees and certifications
- **Research & Publications**: AI/ML Engineer and Data Scientist only
- **CV Quality & Communication**: Clarity and completeness of the CV

The overall score is the sum of the module scores divided by the total available points. The weights per role are in `backend/app/constants/roles.py`.

## Development

### Running Checks
```bash
# From backend/, with the virtual environment active
python -m unittest discover -s tests -p "test*.py"
python -m ruff check app developer tests

# From frontend/
npm run lint
npm test
npm run build
```

The tests use fakes for the LLM, Supabase and Redis, so they need no credentials.

`tests/fixtures/scoring_golden.json` records the exact scores of sample CVs. If a test fails because a score changed on purpose, run the tests once with `UPDATE_GOLDEN=1` and review the fixture's diff.

When extraction or scoring logic changes, raise `SCORE_CACHE_VERSION` in `backend/app/services/score_cache.py` so that cached results from the old logic are not reused.

## Architecture Highlights

- **Asynchronous Processing**: CV processing runs in background tasks for better UX
- **LangGraph Workflows**: Robust, stateful multi-step evaluation pipelines
- **Modular Scoring**: Each scoring dimension is a separate function
- **File Storage**: JSON files for profiles and results, with optional Supabase persistence
- **CORS-Enabled**: Frontend and backend can run independently

## Configuration

Key configuration files:
- `.env.example` - Supported environment variables
- `backend/app/config.py` - Application settings
- `backend/app/constants/roles.py` - Available evaluation roles
- `stitch/DESIGN.md` - UI design system

## Logging

Logs go to standard error with a request ID on every request line. `LOG_LEVEL` sets the level (default `INFO`) and `LOG_JSON=true` switches to one JSON object per line. The request ID is returned in the `x-request-id` response header.

## Future Enhancements

Potential improvements:
- Sign-in, so that candidate results are private
- Database integration (replace JSON storage)
- Batch processing for multiple CVs
- Advanced filtering and analytics dashboard
- Custom role templates
- A/B testing for scoring models

## Author

Ahmad Ali Javed ([@Ahmad3752](https://github.com/Ahmad3752))

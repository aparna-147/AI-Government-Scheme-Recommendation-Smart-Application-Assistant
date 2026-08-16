# AI Government Scheme Recommendation & Smart Application Assistant

An MVP that helps citizens discover and understand Indian government welfare schemes from an official-source directory. It offers secure sign-up, a profile-based recommendation engine, scheme explanations, document checklists, uploads, chatbot guidance, bilingual responses, notifications and selected-portal application preparation.

> Important: This project does **not** claim that AI can submit applications on every Indian government portal. It currently provides checklist/official-link assistance for selected portals and is designed so more integrations can be added later. The government portal remains the final authority for eligibility, deadlines and submission.

## Features

- JWT authentication and SQLite storage
- Personal profile: age, state, category, income, student/farmer status and more
- Explainable recommendations from seeded official scheme entries
- Official link, helpline, guideline summary and personalised document checklist
- Secure local document-upload flow with a production OCR integration point
- English/Hindi chatbot response mode
- Notification reminder endpoint
- Streamlit citizen dashboard and FastAPI Swagger docs
- Official-PDF upload, source-URL validation, extraction, summary and Q&A
- Scheme monitor snapshot, deadline reminders, notification preferences and readiness reports
- Browser voice controls (supported browsers) and safe portal-assistance prefill preview
- Agent layer: profile-completeness, eligibility, recommendation, chatbot and source-monitoring agents
- RAG pipeline: PDF loader, lexical embeddings, local vector store, retriever, source citations and optional grounded OpenAI LLM

## Tech stack

FastAPI, SQLAlchemy, SQLite, JWT, Streamlit and Docker Compose.

## Quick start (Windows PowerShell)

After installing Python 3.11 or newer, the easiest option is to right-click
`run_project.bat` and choose **Run**, or run `./run_project.ps1` in PowerShell.
It creates the virtual environment, installs packages, starts the API and opens
the citizen dashboard.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn backend.main:app --reload
```

Open a second terminal in the project folder:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

Open the UI at `http://localhost:8501`, and API documentation at `http://127.0.0.1:8000/docs`.

## Docker

```powershell
docker compose up --build
```

## Official-portal assistance

Click **Start official portal assistance** from a recommendation. It opens the linked official portal in a visible Chromium browser and attempts to fill only visible, non-sensitive profile fields (name, state, income, occupation and education). Install the browser once after installing requirements:

```powershell
playwright install chromium
```

The citizen must review every field and personally complete login, OTP, CAPTCHA, document upload and final submission. The application never stores portal passwords or automates submission.

## Complete demo workflow

1. User registers once and fills their personal profile, including State and District.
2. User uploads Aadhaar/income/marksheet/bank documents. OCR reads machine-readable text and extracts safe hints; it never stores Aadhaar/PAN numbers.
3. The profile, eligibility and recommendation agents identify matching all-India schemes first, then State- and District-specific entries when their official data is added to the catalogue.
4. The application agent compares the scheme checklist with uploaded document types and shows only the remaining documents/actions.
5. User can chat in Hindi/English, ask questions from official guideline PDFs, and receive grounded RAG answers with source links.
6. User clicks the exact official government portal link. Browser assistance tries to fill detected non-sensitive stored profile fields once, so they do not retype them.
7. User remains in control of login, OTP, CAPTCHA, document upload, review and final submit.
8. Monitor/reminders and optional SMTP/Twilio email/SMS alerts help the user track official sources and deadlines.
9. **Scheme News & Upcoming Forms** gives beginner-friendly summaries of source-linked scholarship/scheme notices, important dates and the documents to prepare before the form opens.

## API overview

| Endpoint | Purpose |
|---|---|
| `POST /api/auth/register`, `/login` | Account and JWT login |
| `GET/PUT /api/profile` | Read/save profile |
| `GET /api/schemes` | Scheme directory |
| `GET /api/recommendations` | Explainable personalised matches |
| `POST /api/documents/upload` | Upload a supporting document |
| `POST /api/chat` | Guidance chatbot |
| `POST /api/guidelines/upload` | Official-PDF extraction and summary |
| `GET /api/monitor`, `/api/reminders` | Source monitoring snapshot and reminders |
| `GET /api/application-report/{scheme_id}` | Document/readiness report |
| `POST /api/monitor/check-live` | User-triggered official-site availability check |
| `POST /api/notifications/test` | Sends configured SMTP/Twilio test reminder |
| `POST /api/automation/start/{scheme_id}` | Opens visible official-portal form assistance after user approval |
| `POST /api/automation/prepare` | Selected-portal checklist preparation |

## Data and safety

The starter dataset includes PM-KISAN, National Scholarship Portal and Ayushman Bharat PM-JAY links. Before a real deployment, replace seed content with verified, versioned government notices/PDFs and add source URLs, review dates and an administrator approval workflow. Never put Aadhaar/PAN numbers, API keys or real citizen documents in Git. Configure encrypted object storage, consent logs, retention rules, role-based access and a proper OCR provider before production.

## LLM and RAG setup

The app works without an LLM key: it searches the local RAG store and returns the best matching official-source extract. To enable grounded LLM answers, copy `.env.example` to `.env` and set `OPENAI_API_KEY`. The answer is then generated only from retrieved scheme/PDF context and returns source URLs in the UI. Never include citizen documents or identity numbers in LLM prompts.

## Suggested future additions

1. Government-PDF ingestion with RAG and citation-level answers.
2. State-wise scheme data ingestion with source monitoring.
3. Playwright adapters for specifically approved portals, with user confirmation before submission.
4. SMS/email reminders and multilingual speech-to-text/text-to-speech.
5. PostgreSQL, migrations, tests, rate limiting and audit logs for production.

## Project layout

```text
backend/
  main.py                    # FastAPI routes and application entry point
  models.py, schemas.py      # Database and validation models
  services/                  # Recommendation logic
  core/security.py           # Password hashing and JWT
  seed.py                    # Starter official scheme catalogue
frontend/
  app.py                     # Streamlit citizen interface
requirements.txt
docker-compose.yml
```

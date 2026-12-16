# EventForge AI — AI Event Planner

EventForge AI is an AI-assisted event-planning application built with **Python, FastAPI, and Google Gemini**. It accepts an event type, date, total budget (INR), and guest count, then generates a proposed schedule, budget allocation, and preparation checklist.

The application uses three role-based AI agents—**Mastermind**, **Workhorse**, and **Devil's Advocate**—alongside Python validation checks to review the generated plan.

## 1. Problem statement

Planning an event involves coordinating schedules, expenses, people, and essential preparations. Managing these details manually can be time-consuming, and a plan may contain budget mismatches, overlapping activities, or missing arrangements.

EventForge AI aims to simplify this process by generating an organized event plan and checking important constraints before returning the result.

## 2. Project objectives

- Generate an event plan from basic event details.
- Divide planning into schedule, budget, and checklist tasks.
- Use specialized AI-agent roles for planning and review.
- Check that the proposed budget matches the requested total.
- Detect overlapping or invalid schedule time slots.
- Return the plan with an activity log showing the agents' work.

## 3. Key features

- **Event input:** event type, date, budget in INR, and number of guests.
- **Mastermind agent:** breaks the event brief into three planning tasks.
- **Workhorse agent:** drafts the schedule, budget, and checklist.
- **Devil's Advocate agent:** reviews the plan for practical issues and missing essentials.
- **Budget validation:** Python checks whether the budget allocation matches the requested total.
- **Schedule validation:** Python checks chronological time slots for overlaps and invalid durations.
- **Agent activity log:** displays planning and review messages with the returned result.
- **Web interface:** a simple form for entering event details and viewing the generated plan.

## 4. Agent workflow

1. The user enters the event type, date, total budget, and guest count.
2. **Mastermind** decomposes the brief into schedule, budget, and checklist tasks.
3. **Workhorse** generates the first version of the event plan.
4. Python `hard_checks` validates the budget total and schedule times.
5. **Devil's Advocate** reviews the plan for overspending, missing essentials, unrealistic timings, insufficient quantities, and vague checklist items.
6. If the plan is not approved, Workhorse receives feedback and generates a revised version. The review loop runs for up to three rounds.
7. The API returns the plan and agent activity log.

## 5. Technology stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend programming language and runtime |
| FastAPI | Web application and API framework |
| Uvicorn | ASGI server |
| Google Gen AI SDK (`google-genai`) | Gemini model integration |
| Pydantic | Validation of incoming event data |
| HTML, CSS, JavaScript | Basic browser interface |
| Docker | Containerized deployment |

The supplied `app.py` configures the Gemini model as `gemini-3.5-flash-lite`.

## 6. Project structure

```text
project/
├── app.py
├── requirements.txt
├── Dockerfile
└── README.md
```

- `app.py` — FastAPI application, agent prompts, Gemini calls, validation logic, API route, and HTML interface.
- `requirements.txt` — Python dependencies.
- `Dockerfile` — container build and application startup instructions.
- `README.md` — project documentation.

## 7. Installation and local setup

### Prerequisites

- Python 3.11 or later
- A Google Gemini API key
- Git (if cloning the repository)

### Step 1: Get the project

Clone your GitHub repository, then open a terminal in the project folder:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

Replace the example values with your actual repository URL and folder name.

### Step 2: Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure the Gemini API key

Set the key as an environment variable. Do not commit your real API key to GitHub.

**Windows PowerShell**

```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

**macOS / Linux**

```bash
export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

### Step 5: Start the application

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Open the application in a browser:

- Web interface: `http://localhost:8000`
- Interactive API documentation: `http://localhost:8000/docs`

## 8. API documentation

### `GET /`

Serves the application's HTML event-planning interface.

### `POST /plan`

Generates an event plan and returns the plan with the agent activity log.

Example request body:

```json
{
  "event_type": "College Tech Fest",
  "date": "2026-12-20",
  "budget": 50000,
  "guests": 200
}
```

The request fields are:

| Field | Type | Description |
|---|---|---|
| `event_type` | String | Type or name of the event |
| `date` | String | Event date |
| `budget` | Number | Total event budget in INR |
| `guests` | Integer | Expected number of guests |

A successful response contains:

- `plan` — generated schedule, budget, and checklist.
- `log` — messages describing agent activity and review rounds.

If processing fails, the response contains an `error` message and the activity log.

## 9. Validation logic

The Python `hard_checks` function performs important deterministic checks:

- Adds the amounts in the proposed budget and compares the result with the requested event budget.
- Sorts schedule activities by start time.
- Detects overlapping activities.
- Checks that each activity's start time is earlier than its end time.
- Reports validation problems with an area, severity, problem description, and suggested fix.

The AI review and Python checks complement each other. These checks cover the conditions implemented in the supplied code; they do not guarantee that every real-world event requirement has been verified.

## 10. Docker deployment

The supplied Dockerfile uses the Python 3.11 slim image, installs the packages in `requirements.txt`, copies the application into the container, and starts Uvicorn.

Build the Docker image:

```bash
docker build -t eventforge-ai .
```

Run the container:

```bash
docker run -p 8080:8080 -e GEMINI_API_KEY="YOUR_GEMINI_API_KEY" eventforge-ai
```

Open `http://localhost:8080`.

For a cloud hosting platform, configure the `GEMINI_API_KEY` environment variable in the service's environment settings and use the start command supported by that platform.

## 11. Security and configuration

- Keep the Gemini API key private.
- Store secrets in environment variables or the hosting platform's secret manager.
- Do not upload `.env` files containing real credentials to a public repository.
- Rotate the API key if it is accidentally exposed.

## 12. Current implementation scope

This document is based on the supplied `app.py`, `requirements.txt`, and `Dockerfile`.

The supplied application implements the `GET /` and `POST /plan` routes and a basic HTML interface. Features described in other project notes—such as Server-Sent Events streaming, `/plan/stream`, refinement endpoints, export functions, saved plan history, and a demo mode—are not present in the supplied `app.py` and are therefore not documented as implemented features here.

The supplied backend reads `GEMINI_API_KEY` when the application starts. Configure this variable before running the app.

## 13. Future improvements

Possible future enhancements include:

- Live agent updates using Server-Sent Events.
- A plan-refinement endpoint for follow-up changes.
- Exporting plans to PDF, CSV, and Markdown.
- Saving and reloading previous event plans.
- Automated tests for API routes and validation rules.
- More detailed venue-specific risk and contingency planning.

## 14. Conclusion

EventForge AI demonstrates how role-based AI agents can support event planning while deterministic Python checks validate selected constraints such as budget totals and schedule overlaps. It brings event information, planning outputs, and review feedback together in one simple application.

---

**Project:** EventForge AI — AI Event Planner  
**Backend:** FastAPI and Google Gemini  
**Runtime:** Python 3.11  

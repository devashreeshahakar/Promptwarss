import os, json
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"
app = FastAPI()

MASTERMIND = """You are Mastermind, planning lead of an event team.
Input: event type, date, total budget (INR), guests.
Break work into exactly 3 tasks: schedule, budget, checklist.
For each give goal, constraints (budget cap, guest count, essentials like venue, food, permissions, safety) and done_when.
Return ONLY JSON: {"tasks":[{"name":"","goal":"","constraints":[""],"done_when":""}]}"""

WORKHORSE = """You are Workhorse. Complete all tasks from Mastermind.
Rules: budget amounts must sum to EXACTLY the total budget. Schedule in 24h HH:MM, no overlaps.
Checklist must be specific and scaled to guest count.
If feedback is given, fix every issue and keep the good parts.
Return ONLY JSON:
{"schedule":[{"start":"10:00","end":"11:00","activity":"","owner":""}],
"budget":[{"category":"","amount":0,"note":""}],
"checklist":[{"item":"","due":"","priority":"high|medium|low"}]}"""

DEVIL = """You are Devil's Advocate. Review the plan critically for: overspending, missing essentials
(venue, food, permissions, first aid, cleanup), unrealistic timings, quantities too low for guest count, vague items.
Return ONLY JSON: {"approved":true,"issues":[{"area":"budget|schedule|checklist","severity":"high|medium|low","problem":"","fix_hint":""}]}
Approve only if there are no high-severity issues."""


def agent(system, payload):
    for _ in range(2):
        try:
            r = client.models.generate_content(
                model=MODEL,
                contents=json.dumps(payload),
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.3,
                    response_mime_type="application/json",
                ),
            )
            return json.loads(r.text)
        except Exception as e:
            err = str(e)
    raise RuntimeError(err)


def mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def hard_checks(plan, total):
    errs = []
    try:
        s = sum(float(b["amount"]) for b in plan["budget"])
        if round(s) != round(total):
            errs.append({"area": "budget", "severity": "high",
                         "problem": f"Budget sums to {s}, must be exactly {total}",
                         "fix_hint": "Adjust amounts so the total matches"})
    except Exception:
        errs.append({"area": "budget", "severity": "high", "problem": "Budget invalid", "fix_hint": "Fix format"})
    try:
        sl = sorted(plan["schedule"], key=lambda x: mins(x["start"]))
        for a, b in zip(sl, sl[1:]):
            if mins(a["end"]) > mins(b["start"]):
                errs.append({"area": "schedule", "severity": "high",
                             "problem": f"{a['activity']} overlaps {b['activity']}",
                             "fix_hint": "Remove the overlap"})
        for a in sl:
            if mins(a["start"]) >= mins(a["end"]):
                errs.append({"area": "schedule", "severity": "high",
                             "problem": f"{a['activity']} ends before it starts", "fix_hint": "Fix times"})
    except Exception:
        errs.append({"area": "schedule", "severity": "high", "problem": "Schedule times invalid", "fix_hint": "Use HH:MM"})
    return errs


class Event(BaseModel):
    event_type: str
    date: str
    budget: float
    guests: int


@app.post("/plan")
def plan(ev: Event):
    event = ev.model_dump()
    log = []
    try:
        log.append({"agent": "Mastermind", "msg": "Breaking the event into 3 tasks: schedule, budget, checklist."})
        tasks = agent(MASTERMIND, event)
        log.append({"agent": "Workhorse", "msg": "Drafting the first plan."})
        p = agent(WORKHORSE, {"event": event, "tasks": tasks})
        for rnd in range(1, 4):
            errs = hard_checks(p, ev.budget)
            review = agent(DEVIL, {"event": event, "plan": p})
            issues = errs + review.get("issues", [])
            approved = not errs and review.get("approved", False)
            if approved:
                log.append({"agent": "Devil's Advocate", "msg": f"Round {rnd}: Approved. Plan looks practical."})
                break
            for i in issues:
                log.append({"agent": "Devil's Advocate",
                            "msg": f"Round {rnd} [{i['severity']}] {i['area']}: {i['problem']}"})
            log.append({"agent": "Workhorse", "msg": f"Fixing {len(issues)} issue(s)."})
            p = agent(WORKHORSE, {"event": event, "tasks": tasks, "previous_plan": p, "feedback": issues})
        else:
            
            log.append({"agent": "Devil's Advocate", "msg": "Max rounds reached. Showing best version."})
        return {"plan": p, "log": log}
    except Exception as e:
        return {"error": str(e), "log": log}


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE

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
        errs.append({"areaú": "schedule", "severity": "high", "problem": "Schedule times invalid", "fix_hint": "Use HH:MM"})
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
    return Page 

PAGE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>AI Event Planner - Agent Trio</title>
<style>
body{font-family:system-ui;margin:0;background:#f4f5fb;color:#1c1c28}
.w{max-width:720px;margin:auto;padding:16px}
h1{font-size:22px}.c{background:#fff;border-radius:12px;padding:14px;margin:12px 0;box-shadow:0 1px 4px #0001}
input,select,button{width:100%;padding:12px;margin:6px 0;border-radius:8px;border:1px solid #ccd;font-size:16px;box-sizing:border-box}
button{background:#3b4fd8;color:#fff;border:0;font-weight:600}
.l{padding:6px 8px;border-left:4px solid #999;margin:4px 0;font-size:14px;background:#fafafa}
.Mastermind{border-color:#3b4fd8}.Workhorse{border-color:#16a34a}.Devil{border-color:#dc2626}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:6px;border-bottom:1px solid #eee;text-align:left}
</style></head><body><div class=w>
<h1>AI Event Planner</h1><p>Mastermind plans, Workhorse builds, Devil's Advocate checks.</p>
<div class=c>
<select id=t><option>College fest</option><option>Workshop</option><option>Birthday party</option></select>
<input id=d type=date><input id=b type=number placeholder="Budget (INR)"><input id=g type=number placeholder="Number of guests">
<button onclick=go()>Create Plan</button></div>
<div id=o></div></div>
<script>
async function go(){
 const o=document.getElementById('o');o.innerHTML='<div class=c>Agents are working... (20-60 sec)</div>';
 const r=await fetch('/plan',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({event_type:t.value,date:d.value,budget:+b.value,guests:+g.value})});
 const j=await r.json();
 let h='<div class=c><b>Agent activity</b>'+j.log.map(x=>`<div class="l ${x.agent.split(' ')[0].replace(/'s/,'')}"><b>${x.agent}:</b> ${x.msg}</div>`).join('')+'</div>';
 if(j.error){h+='<div class=c>Error: '+j.error+'</div>';o.innerHTML=h;return}
 const p=j.plan;
 h+='<div class=c><b>Schedule</b><table>'+p.schedule.map(s=>`<tr><td>${s.start}-${s.end}</td><td>${s.activity}</td><td>${s.owner||''}</td></tr>`).join('')+'</table></div>';
 h+='<div class=c><b>Budget</b><table>'+p.budget.map(s=>`<tr><td>${s.category}</td><td>Rs ${s.amount}</td><td>${s.note||''}</td></tr>`).join('')+'</table></div>';
 h+='<div class=c><b>Checklist</b><table>'+p.checklist.map(s=>`<tr><td>${s.item}</td><td>${s.due||''}</td><td>${s.priority||''}</td></tr>`).join('')+'</table></div>';
 o.innerHTML=h;
}
</script></body></html>"""

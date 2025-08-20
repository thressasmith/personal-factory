# agents/planner.py
from __future__ import annotations
from typing import List
from pydantic import BaseModel, Field
import re

class Step(BaseModel):
    tool: str
    params: dict = Field(default_factory=dict)

class Plan(BaseModel):
    steps: List[Step] = Field(default_factory=list)
    budget_tokens: int = 12000

def _extract_numbers(q: str) -> dict:
    # e.g., "make 6 slides and a 12 minute podcast"
    slides = None; minutes = None
    m = re.search(r'(\d+)\s*(slide|slides)', q, re.I)
    if m: slides = int(m.group(1))
    m = re.search(r'(\d+)\s*(min|mins|minute|minutes)', q, re.I)
    if m: minutes = int(m.group(1))
    return {"slides": slides, "minutes": minutes}

def cheap_plan_from_query(q: str) -> Plan:
    lq = q.lower()
    p = _extract_numbers(lq)

    steps: List[Step] = []
    # Always try web enrichment first
    steps.append(Step(tool="web_enrich", params={"query": q}))

    # Output intents
    want_outputs: List[str] = []
    if any(k in lq for k in ["podcast","narrate","narration","audio","voiceover"]): want_outputs.append("podcast")
    if any(k in lq for k in ["slide","deck","ppt","presentation"]):                 want_outputs.append("slides")
    if any(k in lq for k in ["chart","graph","visualize"]):                         want_outputs.append("chart")
    if any(k in lq for k in ["sheet","spreadsheet","table","excel","csv"]):         want_outputs.append("sheet")
    if any(k in lq for k in ["song","music","rap","lyrics","poem"]):                want_outputs.append("song")
    if any(k in lq for k in ["zip","bundle","pack"]):                               want_outputs.append("zip")

    creative_intent = any(k in lq for k in ["make","create","generate","produce","build","craft","compose","design","write","record"])
    # If creative vibe or unspecified → default bundle
    if creative_intent and not want_outputs:
        want_outputs = ["brief","slides","podcast","zip"]

    # Always include brief when any artifact requested
    if want_outputs and "brief" not in want_outputs:
        want_outputs = ["brief"] + [o for o in want_outputs if o != "brief"]

    # Compose if any outputs, else answer—but always append a last-resort compose
    if want_outputs:
        params = {"topic": q, "outputs": want_outputs}
        if p["slides"]:  params["slides_count"] = p["slides"]
        if p["minutes"]: params["minutes"] = p["minutes"]
        steps.append(Step(tool="compose", params=params))
    else:
        steps.append(Step(tool="ask", params={"query": q}))
        # last-resort create something anyway
        steps.append(Step(tool="compose", params={"topic": q, "outputs": ["brief","slides","podcast","zip"]}))

    return Plan(steps=steps)

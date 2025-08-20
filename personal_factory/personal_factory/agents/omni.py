# agents/omni.py
from agents.tools import run_tool
from agents.planner import cheap_plan_from_query
from typing import Dict, Any, List
import traceback

def _fallback_do_anything(topic: str) -> Dict[str,Any]:
    # Force default bundle even if everything else failed
    try:
        res = run_tool("compose", topic=topic, outputs=["brief","slides","podcast","zip"])
        return {"mode":"FALLBACK", "text":"(fallback bundle created)", "artifacts": res.get("artifacts",[])}
    except Exception:
        traceback.print_exc()
        return {"mode":"FALLBACK", "text":"(fallback failed)", "artifacts":[]}

def execute_tool_plan(query: str) -> Dict[str,Any]:
    plan = cheap_plan_from_query(query)
    notes: List[str] = []
    artifacts: List[Dict[str,Any]] = []
    last_error = None

    for step in plan.steps:
        try:
            res = run_tool(step.tool, **step.params)
            if step.tool == "compose":
                arts = res.get("artifacts", [])
                artifacts.extend(arts)
                notes.append(f"🎛️ {step.tool} ok ({len(arts)} artifacts)")
            else:
                notes.append(f"✅ {step.tool} ok")
        except Exception as e:
            last_error = e
            notes.append(f"⚠️ {step.tool} failed: {e}")
            traceback.print_exc()
            # continue to next step instead of aborting

    # If we reached end with no artifacts for creative intents → fallback bundle
    if not artifacts and any(k in query.lower() for k in ["make","create","generate","produce","build","craft","compose","podcast","slide","deck","ppt","song","chart","sheet","bundle","zip"]):
        fb = _fallback_do_anything(query)
        artifacts.extend(fb.get("artifacts", []))
        notes.append(f"🛟 fallback: {fb.get('text','')}")

    text = "\n".join(notes) if notes else "(done)"
    return {"mode":"PLAN", "text": text, "artifacts": artifacts, "plan": plan.model_dump(), "error": str(last_error) if last_error else None}

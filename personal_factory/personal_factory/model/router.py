# model/router.py
import os

ROUTER = {
    "fast": os.getenv("MODEL_FAST", "gpt-4o-mini"),
    "reason": os.getenv("MODEL_REASON", "claude-3-5-sonnet"),
    "long": os.getenv("MODEL_LONG", "gpt-4o"),
}

def pick(task: str) -> str:
    t = task.lower()
    if any(k in t for k in ["plan","compose","strategy","verify"]): return ROUTER["reason"]
    if any(k in t for k in ["long","ingest","summarize-long"]):    return ROUTER["long"]
    return ROUTER["fast"]

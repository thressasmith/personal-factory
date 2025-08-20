# agents/verify.py
from __future__ import annotations
from typing import List, Dict, Any

def _tokenize(s: str) -> List[str]:
    import re
    return [t for t in re.findall(r"[A-Za-z0-9\-]{3,}", s.lower())]

def fact_check(claims: List[str], passages: List[Dict[str,Any]], min_overlap: int = 5) -> Dict[str,Any]:
    verified, uncertain = [], []
    psets = [set(_tokenize(p.get("text",""))) for p in passages]
    for c in claims:
        ct = set(_tokenize(c))
        support = 0
        for ps in psets:
            if len(ct & ps) >= min_overlap:
                support += 1
                if support >= 2: break
        (verified if support >= 2 else uncertain).append(c)
    return {"verified": verified, "uncertain": uncertain}

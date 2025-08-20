# app/share.py
import time, secrets, json
from app.models import db

def create_share(payload: dict, ttl_hours: int = 72, passcode: str = None) -> str:
    """Create a shareable token for payload data with optional passcode protection"""
    token = secrets.token_urlsafe(16)
    exp = int(time.time()) + ttl_hours * 3600 if ttl_hours > 0 else 9999999999  # far future for permanent
    
    # Add passcode to payload if provided
    if passcode:
        payload["_auth"] = {"passcode": passcode, "protected": True}
    
    with db() as c:
        c.execute("INSERT INTO shares(token,payload,expires_at) VALUES(?,?,?)", 
                 (token, json.dumps(payload), exp))
    return token

def load_share(token: str, passcode: str = None) -> dict | None:
    """Load and validate shared data by token with optional passcode check"""
    with db() as c:
        r = c.execute("SELECT payload,expires_at FROM shares WHERE token=?", (token,)).fetchone()
    
    if not r:
        return None
        
    if int(time.time()) > r["expires_at"]:
        # Clean up expired token
        with db() as c:
            c.execute("DELETE FROM shares WHERE token=?", (token,))
        return None
    
    payload = json.loads(r["payload"])
    
    # Check passcode if share is protected
    auth_info = payload.get("_auth", {})
    if auth_info.get("protected", False):
        required_passcode = auth_info.get("passcode")
        if not passcode or passcode != required_passcode:
            return {"_auth_required": True, "protected": True}
    
    # Remove auth info from returned payload
    if "_auth" in payload:
        payload = payload.copy()
        del payload["_auth"]
        
    return payload

def cleanup_expired_shares():
    """Remove expired share tokens"""
    with db() as c:
        c.execute("DELETE FROM shares WHERE expires_at < ?", (int(time.time()),))
        return c.rowcount

# app/observability.py - Structured logging and observability
import json, time, os, uuid, threading
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import traceback

@dataclass
class LogEntry:
    timestamp: float
    request_id: str
    level: str  # "INFO", "WARN", "ERROR", "DEBUG"
    component: str  # "omni", "compose", "web_enrich", etc.
    message: str
    duration_ms: Optional[float] = None
    model: Optional[str] = None
    tokens_used: Optional[int] = None
    cost_usd: Optional[float] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class StructuredLogger:
    def __init__(self, log_dir: str = "data/logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._current_request_id = None
        
    def set_request_id(self, request_id: str):
        """Set request ID for current thread"""
        self._current_request_id = request_id
    
    def get_request_id(self) -> str:
        """Get or create request ID for current thread"""
        if not self._current_request_id:
            self._current_request_id = uuid.uuid4().hex[:8]
        return self._current_request_id
    
    def log(self, level: str, component: str, message: str, **kwargs):
        """Log a structured entry"""
        entry = LogEntry(
            timestamp=time.time(),
            request_id=self.get_request_id(),
            level=level,
            component=component,
            message=message,
            **kwargs
        )
        
        self._write_log(entry)
    
    def info(self, component: str, message: str, **kwargs):
        self.log("INFO", component, message, **kwargs)
    
    def warn(self, component: str, message: str, **kwargs):
        self.log("WARN", component, message, **kwargs)
    
    def error(self, component: str, message: str, **kwargs):
        # Capture stack trace if error occurred
        if not kwargs.get('error') and not kwargs.get('metadata'):
            kwargs['error'] = traceback.format_exc() if traceback.format_exc().strip() != "NoneType: None" else None
        self.log("ERROR", component, message, **kwargs)
    
    def debug(self, component: str, message: str, **kwargs):
        self.log("DEBUG", component, message, **kwargs)
    
    def time_operation(self, component: str, operation: str):
        """Context manager for timing operations"""
        return TimedOperation(self, component, operation)
    
    def get_logs(self, last_n: int = 200, level: Optional[str] = None, 
                 component: Optional[str] = None, request_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get recent logs with optional filtering"""
        logs = []
        
        # Read from today's log file
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.log_dir / f"{today}.jsonl"
        
        if log_file.exists():
            try:
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                    
                # Get last_n lines and parse
                for line in lines[-last_n:]:
                    try:
                        entry = json.loads(line.strip())
                        
                        # Apply filters
                        if level and entry.get('level') != level:
                            continue
                        if component and entry.get('component') != component:
                            continue
                        if request_id and entry.get('request_id') != request_id:
                            continue
                            
                        logs.append(entry)
                    except:
                        continue
            except:
                pass
        
        return logs[-last_n:]  # Ensure we don't exceed limit
    
    def get_stats(self) -> Dict[str, Any]:
        """Get logging statistics"""
        logs = self.get_logs(1000)  # Sample recent logs
        
        stats = {
            "total_entries": len(logs),
            "by_level": {},
            "by_component": {},
            "avg_duration_ms": 0,
            "total_tokens": 0,
            "total_cost_usd": 0.0,
            "cost_by_model": {}
        }
        
        durations = []
        for log in logs:
            # Count by level
            level = log.get('level', 'UNKNOWN')
            stats["by_level"][level] = stats["by_level"].get(level, 0) + 1
            
            # Count by component
            component = log.get('component', 'unknown')
            stats["by_component"][component] = stats["by_component"].get(component, 0) + 1
            
            # Aggregate metrics
            if log.get('duration_ms'):
                durations.append(log['duration_ms'])
            if log.get('tokens_used'):
                stats["total_tokens"] += log['tokens_used']
            if log.get('cost_usd'):
                stats["total_cost_usd"] += log['cost_usd']
                
            # Track cost by model
            if log.get('model') and log.get('cost_usd'):
                model = log['model']
                if model not in stats["cost_by_model"]:
                    stats["cost_by_model"][model] = {"tokens": 0, "cost_usd": 0.0, "calls": 0}
                stats["cost_by_model"][model]["tokens"] += log.get('tokens_used', 0)
                stats["cost_by_model"][model]["cost_usd"] += log['cost_usd']
                stats["cost_by_model"][model]["calls"] += 1
        
        if durations:
            stats["avg_duration_ms"] = sum(durations) / len(durations)
        
        return stats
    
    def _write_log(self, entry: LogEntry):
        """Write log entry to disk"""
        with self._lock:
            # Use daily log files
            today = datetime.now().strftime("%Y-%m-%d")
            log_file = self.log_dir / f"{today}.jsonl"
            
            try:
                with open(log_file, 'a') as f:
                    f.write(json.dumps(asdict(entry)) + '\n')
            except Exception as e:
                # Fallback to stderr if file write fails
                print(f"LOG WRITE FAILED: {e}", file=os.sys.stderr)
                print(f"ENTRY: {asdict(entry)}", file=os.sys.stderr)

class TimedOperation:
    """Context manager for timing operations"""
    
    def __init__(self, logger: StructuredLogger, component: str, operation: str):
        self.logger = logger
        self.component = component
        self.operation = operation
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        self.logger.debug(self.component, f"Starting {self.operation}")
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration_ms = (time.time() - self.start_time) * 1000
        
        if exc_type:
            self.logger.error(
                self.component, 
                f"Failed {self.operation}",
                duration_ms=duration_ms,
                error=str(exc_val)
            )
        else:
            self.logger.info(
                self.component,
                f"Completed {self.operation}",
                duration_ms=duration_ms
            )

# Global logger instance
logger = StructuredLogger()

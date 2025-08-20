# app/watchdog.py - Crash/timeout watchdog and recovery
import time, asyncio, threading
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from app.observability import logger
from app.checkpoint import checkpoint_manager
import traceback

@dataclass
class WatchdogConfig:
    global_timeout_s: int = 600  # 10 minutes max per job
    step_timeout_s: int = 120    # 2 minutes max per step  
    max_retries: int = 2
    fallback_budget_tokens: int = 2000
    fallback_model: str = "gpt-4o-mini"

class JobWatchdog:
    def __init__(self, config: WatchdogConfig = None):
        self.config = config or WatchdogConfig()
        self._active_jobs = {}  # job_id -> {"start_time": float, "thread": Thread}
        self._lock = threading.Lock()
        
    def start_job(self, job_id: str, job_func: Callable, *args, **kwargs):
        """Start a job with watchdog monitoring"""
        with self._lock:
            if job_id in self._active_jobs:
                logger.warn("watchdog", f"Job {job_id} already running")
                return
                
            # Create monitored thread
            thread = threading.Thread(
                target=self._monitored_job,
                args=(job_id, job_func, args, kwargs),
                daemon=True
            )
            
            self._active_jobs[job_id] = {
                "start_time": time.time(),
                "thread": thread,
                "retries": 0
            }
            
            thread.start()
            logger.info("watchdog", f"Started job {job_id}")
    
    def _monitored_job(self, job_id: str, job_func: Callable, args, kwargs):
        """Execute job with monitoring and recovery"""
        try:
            with logger.time_operation("watchdog", f"job_{job_id}"):
                result = job_func(*args, **kwargs)
                
            checkpoint_manager.update_checkpoint(job_id, status="completed")
            logger.info("watchdog", f"Job {job_id} completed successfully")
            
        except Exception as e:
            logger.error("watchdog", f"Job {job_id} failed", error=str(e))
            self._handle_job_failure(job_id, str(e))
            
        finally:
            with self._lock:
                if job_id in self._active_jobs:
                    del self._active_jobs[job_id]
    
    def _handle_job_failure(self, job_id: str, error: str):
        """Handle job failure with retry/fallback logic"""
        checkpoint = checkpoint_manager.get_checkpoint(job_id)
        if not checkpoint:
            logger.error("watchdog", f"No checkpoint found for failed job {job_id}")
            return
            
        with self._lock:
            job_info = self._active_jobs.get(job_id, {})
            retries = job_info.get("retries", 0)
        
        if retries < self.config.max_retries:
            logger.info("watchdog", f"Retrying job {job_id} (attempt {retries + 1})")
            self._retry_job(job_id, retries + 1)
        else:
            logger.warn("watchdog", f"Job {job_id} exhausted retries, falling back to brief-only")
            self._fallback_to_brief(job_id)
    
    def _retry_job(self, job_id: str, retry_count: int):
        """Retry job with reduced parameters"""
        checkpoint = checkpoint_manager.get_checkpoint(job_id)
        if not checkpoint:
            return
            
        # Update retry count
        with self._lock:
            if job_id in self._active_jobs:
                self._active_jobs[job_id]["retries"] = retry_count
        
        # Reduce scope for retry
        remaining_steps = checkpoint.plan_steps[checkpoint.current_step:]
        if not remaining_steps:
            checkpoint_manager.update_checkpoint(job_id, status="completed")
            return
            
        # Lower budget and simpler model for retry
        retry_kwargs = {
            "budget_tokens": self.config.fallback_budget_tokens,
            "model": self.config.fallback_model,
            "timeout_s": self.config.step_timeout_s // 2
        }
        
        try:
            # Resume from current step with reduced params
            self._resume_from_checkpoint(job_id, retry_kwargs)
        except Exception as e:
            logger.error("watchdog", f"Retry failed for job {job_id}", error=str(e))
            self._fallback_to_brief(job_id)
    
    def _fallback_to_brief(self, job_id: str):
        """Fallback to brief-only output when all else fails"""
        logger.info("watchdog", f"Creating fallback brief for job {job_id}")
        
        checkpoint = checkpoint_manager.get_checkpoint(job_id)
        if not checkpoint:
            return
            
        try:
            # Create minimal brief from whatever we have
            from agents.generate import generate_answer
            from rag.retriever import retrieve
            
            # Get basic context
            sources = retrieve(checkpoint.query, k=3) or []
            answer = generate_answer(checkpoint.query, sources)
            
            # Create simple text artifact
            brief_text = f"# {checkpoint.query}\n\n{answer.summary}\n\n"
            brief_text += "## Key Points\n" + "\n".join([f"- {step}" for step in answer.key_steps])
            
            from pathlib import Path
            import datetime as dt
            
            out_dir = Path("out") / dt.date.today().isoformat()
            out_dir.mkdir(parents=True, exist_ok=True)
            
            brief_file = out_dir / f"fallback_brief_{job_id[:8]}.txt"
            brief_file.write_text(brief_text)
            
            # Register as artifact
            artifact = {
                "title": f"Fallback Brief: {checkpoint.query}",
                "type": "txt",
                "path": str(brief_file),
                "job_id": job_id
            }
            
            checkpoint_manager.add_artifact(job_id, artifact)
            checkpoint_manager.update_checkpoint(job_id, status="completed")
            
            logger.info("watchdog", f"Fallback brief created for job {job_id}")
            
        except Exception as e:
            logger.error("watchdog", f"Fallback brief failed for job {job_id}", error=str(e))
            checkpoint_manager.fail_job(job_id, f"Complete failure: {str(e)}")
    
    def _resume_from_checkpoint(self, job_id: str, retry_kwargs: Dict[str, Any]):
        """Resume job execution from checkpoint"""
        # This would integrate with your existing omni execution
        # For now, just mark as implementation needed
        logger.info("watchdog", f"Resume from checkpoint not yet implemented for {job_id}")
        checkpoint_manager.fail_job(job_id, "Resume not implemented")
    
    def check_timeouts(self):
        """Check for timed out jobs and handle them"""
        now = time.time()
        timed_out = []
        
        with self._lock:
            for job_id, job_info in self._active_jobs.items():
                elapsed = now - job_info["start_time"]
                if elapsed > self.config.global_timeout_s:
                    timed_out.append(job_id)
        
        for job_id in timed_out:
            logger.warn("watchdog", f"Job {job_id} timed out after {self.config.global_timeout_s}s")
            self._handle_job_failure(job_id, "Global timeout")
    
    def get_active_jobs(self) -> List[str]:
        """Get list of currently active job IDs"""
        with self._lock:
            return list(self._active_jobs.keys())
    
    def cleanup_zombies(self):
        """Clean up zombie threads and stale checkpoints"""
        with self._lock:
            dead_jobs = []
            for job_id, job_info in self._active_jobs.items():
                thread = job_info.get("thread")
                if thread and not thread.is_alive():
                    dead_jobs.append(job_id)
            
            for job_id in dead_jobs:
                logger.warn("watchdog", f"Cleaning up zombie job {job_id}")
                del self._active_jobs[job_id]
                checkpoint_manager.fail_job(job_id, "Thread died unexpectedly")

# Global watchdog instance
watchdog = JobWatchdog()

# Background monitoring thread
def start_watchdog_monitor():
    """Start background monitoring thread"""
    def monitor_loop():
        while True:
            try:
                watchdog.check_timeouts()
                watchdog.cleanup_zombies()
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error("watchdog", "Monitor loop error", error=str(e))
                time.sleep(60)  # Wait longer on error
    
    monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
    monitor_thread.start()
    logger.info("watchdog", "Background monitor started")

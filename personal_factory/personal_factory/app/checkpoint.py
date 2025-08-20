# app/checkpoint.py - Job resume and checkpointing system
import json, time, os, uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
import threading

@dataclass
class JobCheckpoint:
    job_id: str
    query: str
    plan_steps: List[Dict[str, Any]]
    completed_steps: List[Dict[str, Any]]
    artifacts: List[Dict[str, Any]]
    current_step: int
    status: str  # "running", "paused", "completed", "failed"
    created_at: float
    updated_at: float
    cost_tokens: int = 0
    cost_usd: float = 0.0
    
class CheckpointManager:
    def __init__(self, checkpoint_dir: str = "data/checkpoints"):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        
    def create_job(self, query: str, plan_steps: List[Dict[str, Any]]) -> str:
        """Create a new job with initial checkpoint"""
        job_id = uuid.uuid4().hex
        now = time.time()
        
        checkpoint = JobCheckpoint(
            job_id=job_id,
            query=query,
            plan_steps=plan_steps,
            completed_steps=[],
            artifacts=[],
            current_step=0,
            status="running",
            created_at=now,
            updated_at=now
        )
        
        self._save_checkpoint(checkpoint)
        return job_id
    
    def update_checkpoint(self, job_id: str, **kwargs) -> bool:
        """Update checkpoint with new data"""
        with self._lock:
            checkpoint = self._load_checkpoint(job_id)
            if not checkpoint:
                return False
                
            for key, value in kwargs.items():
                if hasattr(checkpoint, key):
                    setattr(checkpoint, key, value)
            
            checkpoint.updated_at = time.time()
            self._save_checkpoint(checkpoint)
            return True
    
    def add_artifact(self, job_id: str, artifact: Dict[str, Any]) -> bool:
        """Add artifact to checkpoint"""
        with self._lock:
            checkpoint = self._load_checkpoint(job_id)
            if not checkpoint:
                return False
                
            checkpoint.artifacts.append(artifact)
            checkpoint.updated_at = time.time()
            self._save_checkpoint(checkpoint)
            return True
    
    def complete_step(self, job_id: str, step_result: Dict[str, Any]) -> bool:
        """Mark current step as completed"""
        with self._lock:
            checkpoint = self._load_checkpoint(job_id)
            if not checkpoint:
                return False
                
            checkpoint.completed_steps.append(step_result)
            checkpoint.current_step += 1
            checkpoint.updated_at = time.time()
            
            if checkpoint.current_step >= len(checkpoint.plan_steps):
                checkpoint.status = "completed"
                
            self._save_checkpoint(checkpoint)
            return True
    
    def fail_job(self, job_id: str, error: str) -> bool:
        """Mark job as failed"""
        return self.update_checkpoint(job_id, status="failed", error=error)
    
    def get_checkpoint(self, job_id: str) -> Optional[JobCheckpoint]:
        """Get current checkpoint"""
        return self._load_checkpoint(job_id)
    
    def list_active_jobs(self) -> List[JobCheckpoint]:
        """List all active/resumable jobs"""
        jobs = []
        for checkpoint_file in self.checkpoint_dir.glob("*.json"):
            try:
                checkpoint = self._load_checkpoint(checkpoint_file.stem)
                if checkpoint and checkpoint.status in ["running", "paused"]:
                    jobs.append(checkpoint)
            except:
                continue
        return jobs
    
    def cleanup_old_jobs(self, max_age_hours: int = 168):  # 1 week
        """Clean up old completed/failed jobs"""
        cutoff = time.time() - (max_age_hours * 3600)
        removed = 0
        
        for checkpoint_file in self.checkpoint_dir.glob("*.json"):
            try:
                checkpoint = self._load_checkpoint(checkpoint_file.stem)
                if (checkpoint and 
                    checkpoint.status in ["completed", "failed"] and 
                    checkpoint.updated_at < cutoff):
                    checkpoint_file.unlink()
                    removed += 1
            except:
                continue
                
        return removed
    
    def _save_checkpoint(self, checkpoint: JobCheckpoint):
        """Save checkpoint to disk"""
        checkpoint_file = self.checkpoint_dir / f"{checkpoint.job_id}.json"
        with open(checkpoint_file, 'w') as f:
            json.dump(asdict(checkpoint), f, indent=2)
    
    def _load_checkpoint(self, job_id: str) -> Optional[JobCheckpoint]:
        """Load checkpoint from disk"""
        checkpoint_file = self.checkpoint_dir / f"{job_id}.json"
        if not checkpoint_file.exists():
            return None
            
        try:
            with open(checkpoint_file, 'r') as f:
                data = json.load(f)
            return JobCheckpoint(**data)
        except:
            return None

# Global checkpoint manager
checkpoint_manager = CheckpointManager()

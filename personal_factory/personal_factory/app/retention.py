# app/retention.py - File retention and cleanup policies
import os, time, json
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from app.models import db
from app.observability import logger

@dataclass
class RetentionPolicy:
    name: str
    max_age_days: int
    file_patterns: List[str]  # glob patterns like "*.pdf", "draft_*"
    respect_pinned: bool = True
    dry_run: bool = False

class RetentionManager:
    def __init__(self, base_dir: str = "out"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        
        # Default policies
        self.policies = [
            RetentionPolicy("drafts", 7, ["draft_*"], respect_pinned=False),
            RetentionPolicy("temp_files", 30, ["*.tmp", "*.temp"], respect_pinned=False),
            RetentionPolicy("old_artifacts", 90, ["*.pdf", "*.pptx", "*.xlsx", "*.mp3", "*.png"], respect_pinned=True),
            RetentionPolicy("logs", 30, ["*.log"], respect_pinned=False),
        ]
    
    def get_pinned_files(self) -> set:
        """Get set of file paths that are pinned (should not be deleted)"""
        pinned_files = set()
        
        # Check pinned runs for their artifacts
        with db() as c:
            pinned_runs = c.execute("""
                SELECT result_json FROM runs WHERE pinned = 1
            """).fetchall()
            
            for run in pinned_runs:
                try:
                    result = json.loads(run["result_json"])
                    artifacts = result.get("artifacts", [])
                    for artifact in artifacts:
                        if artifact.get("path"):
                            pinned_files.add(Path(artifact["path"]).resolve())
                except:
                    continue
        
        # Also check for manually pinned artifacts (if we add that feature)
        return pinned_files
    
    def apply_policy(self, policy: RetentionPolicy) -> Dict[str, Any]:
        """Apply a retention policy and return results"""
        logger.info("retention", f"Applying policy: {policy.name}")
        
        cutoff_time = time.time() - (policy.max_age_days * 24 * 3600)
        pinned_files = self.get_pinned_files() if policy.respect_pinned else set()
        
        results = {
            "policy": policy.name,
            "files_scanned": 0,
            "files_deleted": 0,
            "files_skipped_pinned": 0,
            "files_skipped_recent": 0,
            "bytes_freed": 0,
            "errors": []
        }
        
        # Scan all subdirectories
        for pattern in policy.file_patterns:
            for file_path in self.base_dir.rglob(pattern):
                if not file_path.is_file():
                    continue
                    
                results["files_scanned"] += 1
                
                try:
                    # Check if file is recent
                    file_mtime = file_path.stat().st_mtime
                    if file_mtime > cutoff_time:
                        results["files_skipped_recent"] += 1
                        continue
                    
                    # Check if file is pinned
                    if policy.respect_pinned and file_path.resolve() in pinned_files:
                        results["files_skipped_pinned"] += 1
                        logger.debug("retention", f"Skipping pinned file: {file_path}")
                        continue
                    
                    # Delete the file
                    file_size = file_path.stat().st_size
                    
                    if not policy.dry_run:
                        file_path.unlink()
                        logger.info("retention", f"Deleted old file: {file_path}")
                    else:
                        logger.info("retention", f"[DRY RUN] Would delete: {file_path}")
                    
                    results["files_deleted"] += 1
                    results["bytes_freed"] += file_size
                    
                except Exception as e:
                    error_msg = f"Error processing {file_path}: {str(e)}"
                    results["errors"].append(error_msg)
                    logger.error("retention", error_msg)
        
        # Clean up empty directories
        if not policy.dry_run:
            self._cleanup_empty_dirs()
        
        logger.info("retention", f"Policy {policy.name} completed", 
                   metadata={"files_deleted": results["files_deleted"], 
                            "bytes_freed": results["bytes_freed"]})
        
        return results
    
    def apply_all_policies(self, dry_run: bool = False) -> Dict[str, Any]:
        """Apply all retention policies"""
        logger.info("retention", "Starting retention cleanup")
        
        total_results = {
            "policies_applied": 0,
            "total_files_deleted": 0,
            "total_bytes_freed": 0,
            "policy_results": []
        }
        
        for policy in self.policies:
            # Override dry_run setting
            policy.dry_run = dry_run
            
            try:
                result = self.apply_policy(policy)
                total_results["policy_results"].append(result)
                total_results["policies_applied"] += 1
                total_results["total_files_deleted"] += result["files_deleted"]
                total_results["total_bytes_freed"] += result["bytes_freed"]
                
            except Exception as e:
                error_msg = f"Policy {policy.name} failed: {str(e)}"
                logger.error("retention", error_msg)
                total_results["policy_results"].append({
                    "policy": policy.name,
                    "error": error_msg
                })
        
        logger.info("retention", "Retention cleanup completed", 
                   metadata={"total_files_deleted": total_results["total_files_deleted"],
                            "total_bytes_freed": total_results["total_bytes_freed"]})
        
        return total_results
    
    def _cleanup_empty_dirs(self):
        """Remove empty directories in the base directory"""
        for dir_path in sorted(self.base_dir.rglob("*"), reverse=True):
            if dir_path.is_dir() and not any(dir_path.iterdir()):
                try:
                    dir_path.rmdir()
                    logger.debug("retention", f"Removed empty directory: {dir_path}")
                except:
                    pass  # Directory might not be empty due to hidden files
    
    def get_retention_stats(self) -> Dict[str, Any]:
        """Get statistics about files subject to retention policies"""
        stats = {
            "total_files": 0,
            "total_size_bytes": 0,
            "by_age": {"0-7d": 0, "7-30d": 0, "30-90d": 0, "90d+": 0},
            "by_type": {},
            "pinned_files": 0
        }
        
        now = time.time()
        pinned_files = self.get_pinned_files()
        
        for file_path in self.base_dir.rglob("*"):
            if not file_path.is_file():
                continue
                
            stats["total_files"] += 1
            file_size = file_path.stat().st_size
            stats["total_size_bytes"] += file_size
            
            # Age classification
            age_days = (now - file_path.stat().st_mtime) / (24 * 3600)
            if age_days <= 7:
                stats["by_age"]["0-7d"] += 1
            elif age_days <= 30:
                stats["by_age"]["7-30d"] += 1
            elif age_days <= 90:
                stats["by_age"]["30-90d"] += 1
            else:
                stats["by_age"]["90d+"] += 1
            
            # File type
            suffix = file_path.suffix.lower()
            stats["by_type"][suffix] = stats["by_type"].get(suffix, 0) + 1
            
            # Pinned status
            if file_path.resolve() in pinned_files:
                stats["pinned_files"] += 1
        
        return stats

# Global retention manager
retention_manager = RetentionManager()

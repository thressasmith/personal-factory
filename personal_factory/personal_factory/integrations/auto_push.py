# integrations/auto_push.py - Auto-push orchestrator for all integrations
from typing import Dict, Any, List, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor
import time

from config.settings import AUTO_PUSH_ENABLED, AUTO_PUSH_TARGETS
from .notion_client import notion_pusher
from .google_docs import google_docs_pusher
from .obsidian import obsidian_pusher


class AutoPushOrchestrator:
    def __init__(self):
        self.enabled = AUTO_PUSH_ENABLED
        self.targets = [t.strip().lower() for t in AUTO_PUSH_TARGETS if t.strip()]
        self.pushers = {
            "notion": notion_pusher,
            "gdocs": google_docs_pusher,
            "google": google_docs_pusher,  # Alias
            "obsidian": obsidian_pusher,
            "obs": obsidian_pusher  # Alias
        }
        self.executor = ThreadPoolExecutor(max_workers=3)
    
    def is_enabled(self) -> bool:
        """Check if auto-push is enabled"""
        return self.enabled and bool(self.targets)
    
    def get_configured_targets(self) -> List[str]:
        """Get list of properly configured push targets"""
        configured = []
        for target in self.targets:
            pusher = self.pushers.get(target)
            if pusher and pusher.is_configured():
                configured.append(target)
        return configured
    
    def push_artifact(self, artifact: Dict[str, Any], run_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Push artifact to all configured targets"""
        if not self.is_enabled():
            return {"success": False, "error": "Auto-push not enabled"}
        
        results = {}
        configured_targets = self.get_configured_targets()
        
        if not configured_targets:
            return {"success": False, "error": "No configured push targets"}
        
        # Push to each target
        for target in configured_targets:
            pusher = self.pushers.get(target)
            if pusher:
                try:
                    start_time = time.time()
                    result = pusher.push_artifact(artifact, run_context)
                    result["duration_ms"] = int((time.time() - start_time) * 1000)
                    results[target] = result
                except Exception as e:
                    results[target] = {"success": False, "error": str(e)}
        
        # Determine overall success
        success_count = sum(1 for r in results.values() if r.get("success", False))
        overall_success = success_count > 0
        
        return {
            "success": overall_success,
            "targets_pushed": success_count,
            "total_targets": len(configured_targets),
            "results": results
        }
    
    def push_brief(self, title: str, content: str, tags: List[str] = None) -> Dict[str, Any]:
        """Push brief to all configured targets"""
        if not self.is_enabled():
            return {"success": False, "error": "Auto-push not enabled"}
        
        results = {}
        configured_targets = self.get_configured_targets()
        
        if not configured_targets:
            return {"success": False, "error": "No configured push targets"}
        
        # Push to each target
        for target in configured_targets:
            pusher = self.pushers.get(target)
            if pusher:
                try:
                    start_time = time.time()
                    result = pusher.push_brief(title, content, tags)
                    result["duration_ms"] = int((time.time() - start_time) * 1000)
                    results[target] = result
                except Exception as e:
                    results[target] = {"success": False, "error": str(e)}
        
        success_count = sum(1 for r in results.values() if r.get("success", False))
        overall_success = success_count > 0
        
        return {
            "success": overall_success,
            "targets_pushed": success_count,
            "total_targets": len(configured_targets),
            "results": results
        }
    
    async def push_artifact_async(self, artifact: Dict[str, Any], run_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Async version of push_artifact"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, self.push_artifact, artifact, run_context)
    
    async def push_brief_async(self, title: str, content: str, tags: List[str] = None) -> Dict[str, Any]:
        """Async version of push_brief"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, self.push_brief, title, content, tags)
    
    def push_multiple_artifacts(self, artifacts: List[Dict[str, Any]], run_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Push multiple artifacts"""
        if not self.is_enabled():
            return {"success": False, "error": "Auto-push not enabled"}
        
        results = []
        total_pushed = 0
        
        for artifact in artifacts:
            result = self.push_artifact(artifact, run_context)
            results.append({
                "artifact_title": artifact.get("title", "Unknown"),
                "artifact_type": artifact.get("type", "unknown"),
                "push_result": result
            })
            
            if result.get("success"):
                total_pushed += 1
        
        return {
            "success": total_pushed > 0,
            "artifacts_processed": len(artifacts),
            "artifacts_pushed": total_pushed,
            "results": results
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get auto-push system status"""
        status = {
            "enabled": self.enabled,
            "configured_targets": self.get_configured_targets(),
            "available_targets": list(self.pushers.keys()),
            "target_status": {}
        }
        
        for name, pusher in self.pushers.items():
            if name in ["google", "obs"]:  # Skip aliases
                continue
            status["target_status"][name] = {
                "configured": pusher.is_configured(),
                "enabled": name in self.targets
            }
        
        return status
    
    def test_integrations(self) -> Dict[str, Any]:
        """Test all configured integrations"""
        results = {}
        
        for target in self.get_configured_targets():
            pusher = self.pushers.get(target)
            if pusher:
                try:
                    # Test with a simple brief
                    test_title = f"Auto-Push Test - {target.title()}"
                    test_content = f"This is a test from Personal Factory auto-push integration.\n\nTarget: {target}\nTimestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}"
                    
                    result = pusher.push_brief(test_title, test_content, ["test", "auto-push"])
                    results[target] = result
                except Exception as e:
                    results[target] = {"success": False, "error": str(e)}
        
        return results


# Global instance
auto_push_orchestrator = AutoPushOrchestrator()

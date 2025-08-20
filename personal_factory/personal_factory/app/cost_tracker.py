# app/cost_tracker.py - Token and cost tracking utilities
from typing import Dict, Any, Optional
from app.observability import logger

# Model pricing (approximate, in USD per 1K tokens)
MODEL_PRICING = {
    "gpt-4o": {"input": 0.0025, "output": 0.01},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "claude-3-5-sonnet": {"input": 0.003, "output": 0.015},
    "claude-3-haiku": {"input": 0.00025, "output": 0.00125},
}

def estimate_cost(model: str, input_tokens: int, output_tokens: int = 0) -> float:
    """Estimate cost in USD for model usage"""
    if model not in MODEL_PRICING:
        # Default to GPT-4o pricing for unknown models
        pricing = MODEL_PRICING["gpt-4o"]
    else:
        pricing = MODEL_PRICING[model]
    
    input_cost = (input_tokens / 1000) * pricing["input"]
    output_cost = (output_tokens / 1000) * pricing["output"]
    
    return input_cost + output_cost

def log_model_usage(component: str, operation: str, model: str, 
                   input_tokens: int, output_tokens: int = 0, 
                   duration_ms: Optional[float] = None):
    """Log model usage with cost estimation"""
    total_tokens = input_tokens + output_tokens
    estimated_cost = estimate_cost(model, input_tokens, output_tokens)
    
    logger.info(
        component,
        f"Model usage: {operation}",
        model=model,
        tokens_used=total_tokens,
        cost_usd=estimated_cost,
        duration_ms=duration_ms,
        metadata={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "operation": operation
        }
    )
    
    return estimated_cost

def get_run_cost_summary(run_id: str) -> Dict[str, Any]:
    """Get cost summary for a specific run"""
    logs = logger.get_logs(last_n=1000, request_id=run_id)
    
    summary = {
        "run_id": run_id,
        "total_tokens": 0,
        "total_cost_usd": 0.0,
        "by_model": {},
        "by_operation": {}
    }
    
    for log in logs:
        if log.get("tokens_used") and log.get("cost_usd"):
            tokens = log["tokens_used"]
            cost = log["cost_usd"]
            model = log.get("model", "unknown")
            operation = log.get("metadata", {}).get("operation", "unknown")
            
            summary["total_tokens"] += tokens
            summary["total_cost_usd"] += cost
            
            # By model
            if model not in summary["by_model"]:
                summary["by_model"][model] = {"tokens": 0, "cost_usd": 0.0}
            summary["by_model"][model]["tokens"] += tokens
            summary["by_model"][model]["cost_usd"] += cost
            
            # By operation
            if operation not in summary["by_operation"]:
                summary["by_operation"][operation] = {"tokens": 0, "cost_usd": 0.0}
            summary["by_operation"][operation]["tokens"] += tokens
            summary["by_operation"][operation]["cost_usd"] += cost
    
    return summary

# app/chat_tracking.py - Chat cost tracking and error handling
import time
from typing import Dict, Any
from app.observability import logger
from app.cost_tracker import calculate_cost_for_run

class ChatTracker:
    """Track chat costs, errors, and retention"""
    
    @staticmethod
    def track_message_cost(conv_id: str, tokens_used: int, model: str = "gpt-3.5"):
        """Track cost for a chat message"""
        try:
            # Estimate cost (simplified)
            cost_per_token = 0.002 / 1000  # $0.002 per 1K tokens
            estimated_cost = tokens_used * cost_per_token
            
            logger.info("chat_cost", f"Conversation {conv_id} used {tokens_used} tokens, cost: ${estimated_cost:.4f}")
            
            return {
                "tokens": tokens_used,
                "cost_usd": estimated_cost,
                "model": model
            }
        except Exception as e:
            logger.error("chat_cost", f"Cost tracking failed: {e}")
            return {"tokens": 0, "cost_usd": 0.0, "model": model}
    
    @staticmethod
    def handle_chat_error(conv_id: str, error: Exception, context: str = ""):
        """Handle and log chat errors gracefully"""
        error_msg = str(error)
        
        # Log the error
        logger.error("chat_error", f"Conv {conv_id}: {error_msg}", metadata={
            "context": context,
            "error_type": type(error).__name__
        })
        
        # Generate user-friendly error message
        if "timeout" in error_msg.lower():
            return "⏱️ The request took too long. Please try a simpler question."
        elif "rate limit" in error_msg.lower():
            return "🚦 I'm handling many requests right now. Please wait a moment and try again."
        elif "network" in error_msg.lower() or "connection" in error_msg.lower():
            return "🌐 I'm having trouble connecting to external services. Please try again."
        else:
            return "⚠️ I encountered an issue processing your request. Please try rephrasing your question."
    
    @staticmethod
    def should_cleanup_conversation(conv_id: str, days_old: int = 30) -> bool:
        """Check if conversation should be cleaned up based on retention policy"""
        try:
            from app.chat_models import get_conversation
            conv = get_conversation(conv_id)
            
            if not conv:
                return False
            
            # Don't cleanup pinned conversations
            if conv.get('pinned'):
                return False
            
            # Check age
            created_at = conv.get('created_at', 0)
            cutoff_time = time.time() - (days_old * 24 * 60 * 60)
            
            return created_at < cutoff_time
            
        except Exception as e:
            logger.error("chat_retention", f"Retention check failed: {e}")
            return False
    
    @staticmethod
    def get_conversation_stats(conv_id: str) -> Dict[str, Any]:
        """Get stats for a conversation"""
        try:
            from app.chat_models import get_messages, get_conversation
            
            conv = get_conversation(conv_id)
            messages = get_messages(conv_id)
            
            if not conv or not messages:
                return {}
            
            # Calculate stats
            user_messages = [m for m in messages if m['role'] == 'user']
            assistant_messages = [m for m in messages if m['role'] == 'assistant']
            
            # Estimate total tokens (rough)
            total_chars = sum(len(m['content']) for m in messages)
            estimated_tokens = total_chars // 4  # Rough estimate
            
            return {
                "conversation_id": conv_id,
                "created_at": conv.get('created_at'),
                "message_count": len(messages),
                "user_messages": len(user_messages),
                "assistant_messages": len(assistant_messages),
                "estimated_tokens": estimated_tokens,
                "estimated_cost_usd": estimated_tokens * 0.002 / 1000,
                "pinned": conv.get('pinned', False)
            }
            
        except Exception as e:
            logger.error("chat_stats", f"Stats calculation failed: {e}")
            return {"error": str(e)}

# Global tracker instance
chat_tracker = ChatTracker()

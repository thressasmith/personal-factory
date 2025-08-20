# app/chat_simple.py - Simplified chat assistant
from typing import Dict, Any, List
from app.chat_models import add_message, get_messages
from app.chat_utils import ChatUtils
from app.chat_handlers import ChatHandlers
from app.chat_memory import chat_memory
from app.observability import logger

class SimpleChatAssistant:
    """Simplified chat assistant with clear responsibilities"""
    
    async def process_message(self, conv_id: str, user_message: str) -> Dict[str, Any]:
        """Process a user message and generate response"""
        try:
            # Add user message
            add_message(conv_id, "user", user_message)
            
            # Detect intent
            intent = ChatUtils.detect_intent(user_message)
            
            # Route to appropriate handler
            if intent == 'greeting':
                response = ChatHandlers.handle_greeting(user_message)
            elif intent == 'research':
                response = ChatHandlers.handle_research(user_message)
            elif intent.startswith('create'):
                response = ChatHandlers.handle_creation(user_message, intent)
            else:
                response = ChatHandlers.handle_general(user_message)
            
            # Add assistant response
            add_message(
                conv_id, 
                "assistant", 
                response['content'],
                metadata=response
            )
            
            # Store in long-term memory
            try:
                chat_memory.store_conversation_turn(
                    conv_id, user_message, response['content']
                )
            except Exception as e:
                logger.warning("chat", f"Memory storage failed: {e}")
            
            # Get suggestions
            suggestions = ChatUtils.get_suggestions(
                intent, 
                response.get('artifacts', [])
            )
            
            return {
                "success": True,
                "reply": response['content'],
                "conv_id": conv_id,
                "messages": get_messages(conv_id),
                "artifacts": response.get('artifacts', []),
                "suggestions": suggestions,
                "intent": intent
            }
            
        except Exception as e:
            logger.error("chat", f"Error processing message: {str(e)}")
            
            error_response = f"⚠️ I had trouble processing your message. Please try again!"
            add_message(conv_id, "assistant", error_response)
            
            return {
                "success": False,
                "reply": error_response,
                "conv_id": conv_id,
                "messages": get_messages(conv_id),
                "error": str(e)
            }

# Global instance
simple_chat_assistant = SimpleChatAssistant()

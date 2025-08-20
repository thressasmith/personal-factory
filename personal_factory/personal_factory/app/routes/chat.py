# app/routes/chat.py - Chat API endpoints
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import asyncio

from app.chat_models import (
    create_conversation, get_conversation, list_conversations,
    update_conversation_title, delete_conversation, pin_conversation,
    get_messages, search_messages, get_conversation_stats,
    auto_generate_title
)
from app.chat_simple import simple_chat_assistant
from app.observability import logger

router = APIRouter(prefix="/chat", tags=["chat"])

# Request/Response models
class NewChatRequest(BaseModel):
    title: Optional[str] = None

class ChatMessageRequest(BaseModel):
    message: str

class UpdateTitleRequest(BaseModel):
    title: str

class SearchRequest(BaseModel):
    query: str
    limit: Optional[int] = 50

class SuggestedResponse(BaseModel):
    suggestions: List[str]

# Chat management endpoints
@router.post("/new")
def create_new_chat(request: NewChatRequest = None):
    """Create a new conversation"""
    try:
        title = request.title if request else None
        conv_id = create_conversation(title)
        
        logger.info("chat", f"Created new conversation: {conv_id}")
        
        return {
            "success": True,
            "conv_id": conv_id,
            "title": title or "New Chat"
        }
        
    except Exception as e:
        logger.error("chat", f"Failed to create conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{conv_id}")
async def send_message(conv_id: str, request: ChatMessageRequest):
    """Send a message to a conversation and get assistant response"""
    try:
        # Verify conversation exists
        conversation = get_conversation(conv_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Process the message through the assistant
        result = await simple_chat_assistant.process_message(conv_id, request.message)
        
        logger.info("chat", f"Processed message in conversation {conv_id}")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to process message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{conv_id}")
def get_conversation_history(conv_id: str):
    """Get full conversation history"""
    try:
        # Verify conversation exists
        conversation = get_conversation(conv_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Get all messages
        messages = get_messages(conv_id)
        
        return {
            "success": True,
            "conversation": conversation,
            "messages": messages
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to get conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/list")
def list_user_conversations(limit: int = 50):
    """List all conversations with metadata"""
    try:
        conversations = list_conversations(limit)
        
        return {
            "success": True,
            "conversations": conversations,
            "total": len(conversations)
        }
        
    except Exception as e:
        logger.error("chat", f"Failed to list conversations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{conv_id}/title")
def update_chat_title(conv_id: str, request: UpdateTitleRequest):
    """Update conversation title"""
    try:
        success = update_conversation_title(conv_id, request.title)
        
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        logger.info("chat", f"Updated title for conversation {conv_id}")
        
        return {
            "success": True,
            "title": request.title
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to update title: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{conv_id}/auto-title")
def auto_title_conversation(conv_id: str):
    """Auto-generate conversation title based on content"""
    try:
        new_title = auto_generate_title(conv_id)
        success = update_conversation_title(conv_id, new_title)
        
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {
            "success": True,
            "title": new_title
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to auto-generate title: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{conv_id}")
def delete_chat(conv_id: str):
    """Delete a conversation and all its messages"""
    try:
        success = delete_conversation(conv_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        logger.info("chat", f"Deleted conversation {conv_id}")
        
        return {
            "success": True,
            "message": "Conversation deleted"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to delete conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{conv_id}/pin")
def pin_chat(conv_id: str, pinned: bool = True):
    """Pin or unpin a conversation"""
    try:
        success = pin_conversation(conv_id, pinned)
        
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        action = "pinned" if pinned else "unpinned"
        logger.info("chat", f"Conversation {conv_id} {action}")
        
        return {
            "success": True,
            "pinned": pinned,
            "message": f"Conversation {action}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to pin conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Search and discovery
@router.post("/search")
def search_chat_history(request: SearchRequest):
    """Search across all conversations"""
    try:
        results = search_messages(request.query, request.limit)
        
        return {
            "success": True,
            "query": request.query,
            "results": results,
            "total": len(results)
        }
        
    except Exception as e:
        logger.error("chat", f"Failed to search conversations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
def get_chat_stats():
    """Get chat usage statistics"""
    try:
        stats = get_conversation_stats()
        
        return {
            "success": True,
            "stats": stats
        }
        
    except Exception as e:
        logger.error("chat", f"Failed to get chat stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# AI suggestions and improvements
@router.get("/{conv_id}/suggestions")
def get_suggested_responses(conv_id: str) -> SuggestedResponse:
    """Get suggested follow-up questions/prompts"""
    try:
        # Get recent messages for context
        messages = get_messages(conv_id, limit=5)
        
        if not messages:
            suggestions = [
                "What can you help me with?",
                "Create a presentation about...",
                "Research information on..."
            ]
        else:
            # Generate contextual suggestions based on conversation
            last_assistant_msg = None
            for msg in reversed(messages):
                if msg['role'] == 'assistant':
                    last_assistant_msg = msg
                    break
            
            if last_assistant_msg:
                content = last_assistant_msg['content'].lower()
                
                # Context-aware suggestions
                if 'artifact' in content or 'created' in content:
                    suggestions = [
                        "Can you modify this?",
                        "Create another version",
                        "Export this differently"
                    ]
                elif 'research' in content or 'information' in content:
                    suggestions = [
                        "Tell me more about this",
                        "What are the implications?",
                        "Can you find related topics?"
                    ]
                elif any(word in content for word in ['?', 'question', 'explain']):
                    suggestions = [
                        "Can you give an example?",
                        "How does this work in practice?",
                        "What are the alternatives?"
                    ]
                else:
                    suggestions = [
                        "That's helpful, what's next?",
                        "Can you elaborate on this?",
                        "How can I use this information?"
                    ]
            else:
                suggestions = [
                    "Thanks! What else can you help with?",
                    "Can you create something based on this?",
                    "What should I know about this topic?"
                ]
        
        return SuggestedResponse(suggestions=suggestions)
        
    except Exception as e:
        logger.error("chat", f"Failed to get suggestions: {str(e)}")
        return SuggestedResponse(suggestions=["What else can I help you with?"])

# Message management
@router.get("/{conv_id}/messages/{message_id}")
def get_message_details(conv_id: str, message_id: str):
    """Get detailed information about a specific message"""
    try:
        messages = get_messages(conv_id)
        message = next((msg for msg in messages if msg['id'] == message_id), None)
        
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        return {
            "success": True,
            "message": message
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("chat", f"Failed to get message details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

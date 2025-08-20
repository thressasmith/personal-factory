# app/chat_utils.py - Simple chat utilities and intent detection
import re
from typing import List, Dict, Any

class ChatUtils:
    """Simple utilities for chat processing"""
    
    @staticmethod
    def detect_intent(message: str) -> str:
        """Simple intent detection"""
        msg_lower = message.lower()
        
        # Artifact creation intents
        if any(word in msg_lower for word in ['make', 'create', 'generate', 'build']):
            if any(word in msg_lower for word in ['slides', 'presentation', 'deck']):
                return 'create_slides'
            elif any(word in msg_lower for word in ['chart', 'graph', 'visualization']):
                return 'create_chart'
            elif any(word in msg_lower for word in ['podcast', 'audio']):
                return 'create_podcast'
            elif any(word in msg_lower for word in ['document', 'report', 'brief']):
                return 'create_document'
            else:
                return 'create_general'
        
        # Research intents
        if any(word in msg_lower for word in ['what', 'how', 'why', 'when', 'where', '?']):
            return 'research'
        
        # Greetings
        if any(word in msg_lower for word in ['hello', 'hi', 'hey']):
            return 'greeting'
        
        return 'general'
    
    @staticmethod
    def extract_topic(message: str) -> str:
        """Extract topic from message"""
        # Remove common action words
        topic = re.sub(r'\b(make|create|generate|build|about|on|regarding)\b', '', message, flags=re.IGNORECASE)
        topic = re.sub(r'\b(slides?|presentation|chart|podcast|document)\b', '', topic, flags=re.IGNORECASE)
        topic = ' '.join(topic.split()).strip()
        return topic or "General Topic"
    
    @staticmethod
    def format_response(content: str, artifacts: List[Dict] = None) -> str:
        """Format chat response with artifacts"""
        response_parts = [content]
        
        if artifacts:
            response_parts.append("\n\n**Created Artifacts:**")
            for artifact in artifacts:
                if artifact.get('path'):
                    title = artifact.get('title', 'Untitled')
                    file_type = artifact.get('type', 'file').upper()
                    rel_path = artifact['path'].replace('out/', '')
                    response_parts.append(f"📎 **{title}** ({file_type}) - [Download](/files/{rel_path})")
        
        return '\n'.join(response_parts)
    
    @staticmethod
    def get_suggestions(intent: str, artifacts: List[Dict] = None) -> List[str]:
        """Get contextual suggestions"""
        if intent == 'greeting':
            return [
                "What can you help me with?",
                "Create a presentation about...",
                "Research information on..."
            ]
        elif intent.startswith('create'):
            return [
                "Can you modify this?",
                "Create another version",
                "Export this differently"
            ]
        elif intent == 'research':
            return [
                "Tell me more about this",
                "What are the implications?",
                "Can you find related topics?"
            ]
        else:
            return [
                "That's helpful, what's next?",
                "Can you elaborate?",
                "How can I use this?"
            ]

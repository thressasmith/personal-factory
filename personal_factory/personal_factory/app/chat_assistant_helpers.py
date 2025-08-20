# Additional helper methods for chat assistant

            # Use a simple completion for general conversation
            try:
                # This would integrate with your model router
                # For now, using a simple response generation
                response_content = self._generate_simple_response(message, context_text)
                
                return {
                    'content': response_content,
                    'metadata': {
                        'type': 'general_conversation',
                        'model': model_name if 'model_name' in locals() else 'default'
                    }
                }
                
            except Exception as e:
                logger.error("chat_assistant", f"General conversation failed: {e}")
                return {
                    'content': f"I understand you're trying to chat with me, but I'm having some technical difficulties. Could you try rephrasing your message?",
                    'metadata': {'type': 'error', 'error': str(e)}
                }
                
        except Exception as e:
            logger.error("chat_assistant", f"General conversation handling failed: {e}")
            return {
                'content': f"⚠️ I had trouble processing your message: {str(e)}\n\nLet's try that again!",
                'metadata': {'type': 'error', 'error': str(e)}
            }

    def _extract_topic(self, message: str, context: List[Dict]) -> str:
        """Extract topic from user message and context"""
        # Simple topic extraction
        message_clean = re.sub(r'\b(make|create|generate|build|produce|give me|show me)\b', '', message, flags=re.IGNORECASE).strip()
        
        # Remove artifact type words to get the core topic
        for keyword in self.artifact_keywords:
            message_clean = re.sub(rf'\b{keyword}\b', '', message_clean, flags=re.IGNORECASE)
        
        # Clean up the result
        topic = ' '.join(message_clean.split())
        
        # If topic is too short, try to get context from conversation
        if len(topic) < 5 and context:
            for msg in reversed(context[-5:]):  # Look at last 5 messages
                if msg['role'] == 'user' and len(msg['content']) > 10:
                    context_topic = msg['content'][:100]
                    if any(word in context_topic.lower() for word in ['about', 'on', 'regarding']):
                        topic = context_topic
                        break
        
        return topic or "General Topic"

    def _build_conversation_context(self, messages: List[Dict]) -> str:
        """Build conversation context string from messages"""
        if not messages:
            return "No previous conversation."
        
        context_parts = []
        for msg in messages[-10:]:  # Last 10 messages for context
            role = msg['role'].title()
            content = msg['content'][:200] + "..." if len(msg['content']) > 200 else msg['content']
            context_parts.append(f"{role}: {content}")
        
        return "\n".join(context_parts)

    def _fallback_answer(self, question: str, sources: List[Dict]) -> str:
        """Generate a fallback answer when main generation fails"""
        if sources:
            source_snippets = []
            for source in sources[:3]:
                title = source.get('title', 'Source')
                content = source.get('content', '')[:150]
                source_snippets.append(f"From {title}: {content}...")
            
            return f"Based on the available sources:\n\n" + "\n\n".join(source_snippets) + f"\n\nThis information relates to your question: \"{question}\""
        else:
            return f"I don't have specific information about \"{question}\" in my current knowledge base. Could you provide more context or try rephrasing your question?"

    async def _fallback_general_answer(self, message: str) -> str:
        """Generate a fallback general answer"""
        return f"I understand you're asking about \"{message}\". While I don't have specific information about this topic right now, I'm here to help! Could you:\n\n1. Provide more context or details\n2. Ask me to research this topic\n3. Request specific artifacts like slides or reports\n\nWhat would be most helpful for you?"

    def _generate_simple_response(self, message: str, context: str) -> str:
        """Generate a simple response for general conversation"""
        message_lower = message.lower()
        
        # Handle greetings
        if any(word in message_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']):
            return "Hello! I'm your Personal Factory AI assistant. How can I help you today? I can:\n\n- Answer questions and research topics\n- Create presentations, charts, and reports\n- Generate podcasts and videos\n- Help with data analysis\n\nWhat would you like to work on?"
        
        # Handle thanks
        if any(word in message_lower for word in ['thank', 'thanks', 'appreciate']):
            return "You're welcome! I'm always here to help. Is there anything else you'd like to work on together?"
        
        # Handle help requests
        if any(word in message_lower for word in ['help', 'what can you do', 'capabilities']):
            return """I'm your Personal Factory AI assistant! Here's what I can help you with:

**📝 Content Creation:**
- Generate presentations, slides, and decks
- Create detailed reports and briefs
- Build charts and data visualizations
- Produce spreadsheets and data tables

**🎯 Research & Analysis:**
- Answer questions using web search and knowledge base
- Research topics and provide citations
- Analyze data and trends

**🎵 Media Production:**
- Create podcasts and audio content
- Generate narrated video presentations
- Combine slides with audio

**💬 Natural Conversation:**
- Have discussions about any topic
- Provide explanations and tutorials
- Help brainstorm ideas

Just ask me naturally! For example:
- "Create a presentation about renewable energy"
- "What are the latest trends in AI?"
- "Make me a podcast about productivity tips"

What would you like to explore?"""
        
        # Default conversational response
        return f"I understand you're saying: \"{message}\"\n\nI'm here to help! Could you let me know what specific task you'd like assistance with? I can research topics, create presentations, generate reports, or just have a conversation about whatever interests you."

# Create global assistant instance
chat_assistant = ChatAssistant()

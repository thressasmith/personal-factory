# app/chat_assistant.py - Chat assistant pipeline with RAG, web enrich, and compose integration
import re
import json
from typing import List, Dict, Any, Optional, Tuple
from app.chat_models import get_messages, add_message
from rag.retriever import retrieve
from agents.web_enrich import build_web_context_multi
from app.services.compose_service import run_compose
from agents.generate import generate_answer
from config.settings import MODEL_REASON, MODEL_FAST
from model.router import route_to_model
from app.observability import logger
from app.chat_memory import chat_memory

class ChatAssistant:
    def __init__(self):
        self.max_context_messages = 20
        self.max_tokens_context = 8000
        self.artifact_keywords = [
            'slides', 'presentation', 'deck', 'ppt', 'powerpoint',
            'chart', 'graph', 'visualization', 'plot',
            'podcast', 'audio', 'narration', 'voice',
            'sheet', 'spreadsheet', 'excel', 'table', 'data',
            'pdf', 'document', 'report', 'brief', 'summary',
            'video', 'mp4', 'recording', 'movie'
        ]
        self.research_keywords = [
            'research', 'find', 'search', 'lookup', 'investigate',
            'what is', 'who is', 'where is', 'when did', 'how does',
            'explain', 'define', 'tell me about', 'information about'
        ]

    async def process_message(self, conv_id: str, user_message: str) -> Dict[str, Any]:
        """
        Process a user message and generate assistant response
        """
        try:
            # Add user message to database
            user_msg_id = add_message(conv_id, "user", user_message)
            
            # Get conversation context
            context_messages = get_messages(conv_id, limit=self.max_context_messages)
            
            # Analyze intent
            intent = self._analyze_intent(user_message)
            
            # Generate response based on intent
            if intent['type'] == 'artifact_request':
                response = await self._handle_artifact_request(
                    conv_id, user_message, context_messages, intent
                )
            elif intent['type'] == 'research_question':
                response = await self._handle_research_question(
                    conv_id, user_message, context_messages, intent
                )
            else:
                response = await self._handle_general_conversation(
                    conv_id, user_message, context_messages, intent
                )
            
            # Add assistant response to database
            assistant_msg_id = add_message(
                conv_id, 
                "assistant", 
                response['content'],
                metadata=response.get('metadata', {})
            )
            
            # Store conversation turn in long-term memory
            try:
                chat_memory.store_conversation_turn(
                    conv_id, 
                    user_message, 
                    response['content'],
                    response.get('metadata', {})
                )
            except Exception as e:
                logger.warning("chat_assistant", f"Failed to store in long-term memory: {e}")
            
            # Get updated conversation
            updated_messages = get_messages(conv_id)
            
            return {
                "success": True,
                "reply": response['content'],
                "conv_id": conv_id,
                "messages": updated_messages,
                "artifacts": response.get('artifacts', []),
                "citations": response.get('citations', []),
                "metadata": response.get('metadata', {})
            }
            
        except Exception as e:
            logger.error("chat_assistant", f"Error processing message: {str(e)}")
            
            # Add error response to conversation
            error_response = f"⚠️ I encountered an error processing your message: {str(e)}\n\nPlease try rephrasing your request or ask me something else."
            add_message(conv_id, "assistant", error_response)
            
            return {
                "success": False,
                "reply": error_response,
                "conv_id": conv_id,
                "messages": get_messages(conv_id),
                "error": str(e)
            }

    def _analyze_intent(self, message: str) -> Dict[str, Any]:
        """Analyze user message to determine intent"""
        message_lower = message.lower()
        
        # Check for artifact requests
        artifact_matches = []
        for keyword in self.artifact_keywords:
            if keyword in message_lower:
                artifact_matches.append(keyword)
        
        # Check for research questions
        research_matches = []
        for keyword in self.research_keywords:
            if keyword in message_lower:
                research_matches.append(keyword)
        
        # Extract requested outputs using regex
        output_patterns = {
            'slides': r'\b(slides?|presentation|deck|ppt)\b',
            'chart': r'\b(chart|graph|visualization|plot)\b',
            'podcast': r'\b(podcast|audio|narration)\b',
            'sheet': r'\b(sheet|spreadsheet|excel|table)\b',
            'pdf': r'\b(pdf|document|report|brief)\b',
            'video': r'\b(video|mp4|recording)\b'
        }
        
        requested_outputs = []
        for output_type, pattern in output_patterns.items():
            if re.search(pattern, message_lower):
                requested_outputs.append(output_type)
        
        # Determine primary intent
        if artifact_matches and any(word in message_lower for word in ['make', 'create', 'generate', 'build', 'produce']):
            return {
                'type': 'artifact_request',
                'outputs': requested_outputs or ['brief'],  # Default to brief
                'keywords': artifact_matches,
                'confidence': 0.9
            }
        elif research_matches or any(word in message_lower for word in ['?', 'how', 'what', 'why', 'when', 'where']):
            return {
                'type': 'research_question',
                'keywords': research_matches,
                'confidence': 0.8
            }
        else:
            return {
                'type': 'general_conversation',
                'confidence': 0.6
            }

    async def _handle_artifact_request(self, conv_id: str, message: str, context: List[Dict], intent: Dict) -> Dict[str, Any]:
        """Handle requests for artifact generation"""
        try:
            # Extract topic from conversation context
            topic = self._extract_topic(message, context)
            
            # Determine outputs
            outputs = intent.get('outputs', ['brief'])
            
            # Run compose pipeline
            compose_result = run_compose(
                topic=topic,
                outputs=outputs,
                slides_count=10,
                minutes=8
            )
            
            if compose_result.get('ok'):
                artifacts = compose_result.get('artifacts', [])
                
                # Create response with artifact previews
                response_parts = [
                    f"I've created {len(artifacts)} artifact(s) for **{topic}**:",
                    ""
                ]
                
                for artifact in artifacts:
                    if artifact.get('path'):
                        artifact_type = artifact.get('type', 'file').upper()
                        title = artifact.get('title', 'Untitled')
                        status = " (draft)" if artifact.get('is_draft') else ""
                        
                        response_parts.append(f"📎 **{title}**{status}")
                        response_parts.append(f"   Type: {artifact_type}")
                        
                        # Add download link
                        rel_path = artifact['path'].replace('out/', '')
                        response_parts.append(f"   [Download](/files/{rel_path})")
                        response_parts.append("")
                
                if compose_result.get('zip_path'):
                    zip_rel_path = compose_result['zip_path'].replace('out/', '')
                    response_parts.append(f"📦 **Complete Bundle**: [Download ZIP](/files/{zip_rel_path})")
                
                return {
                    'content': '\n'.join(response_parts),
                    'artifacts': artifacts,
                    'metadata': {
                        'type': 'artifact_generation',
                        'topic': topic,
                        'outputs': outputs,
                        'compose_result': compose_result
                    }
                }
            else:
                return {
                    'content': f"⚠️ I had trouble creating the artifacts for **{topic}**. The compose pipeline returned an error. Would you like me to try a different approach?",
                    'metadata': {'type': 'error', 'error': 'compose_failed'}
                }
                
        except Exception as e:
            return {
                'content': f"⚠️ I encountered an error while creating artifacts: {str(e)}\n\nLet me know if you'd like me to try again or help you in a different way.",
                'metadata': {'type': 'error', 'error': str(e)}
            }

    async def _handle_research_question(self, conv_id: str, message: str, context: List[Dict], intent: Dict) -> Dict[str, Any]:
        """Handle research and factual questions"""
        try:
            # First try local RAG
            local_results = retrieve(message, k=5)
            
            # Then try web enrichment for recent/specific info
            web_results = []
            try:
                web_context = build_web_context_multi([message], max_pages=3)
                if web_context:
                    web_results = web_context.get('sources', [])
            except Exception as e:
                logger.warning("chat_assistant", f"Web enrichment failed: {e}")
            
            # Combine sources
            all_sources = (local_results or []) + web_results
            
            # Generate answer using RAG + web context
            if all_sources:
                # Build context for the model
                context_text = "\n\n".join([
                    f"Source: {src.get('title', 'Unknown')}\n{src.get('content', '')}"
                    for src in all_sources[:8]  # Limit to avoid token overflow
                ])
                
                # Generate answer with citations
                answer_prompt = f"""Based on the following sources, answer the user's question: "{message}"

Sources:
{context_text}

Provide a comprehensive answer with inline citations using [Source N] format."""

                try:
                    answer_result = generate_answer(answer_prompt, context=all_sources[:5])
                    
                    if answer_result and hasattr(answer_result, 'summary'):
                        response_content = answer_result.summary
                    else:
                        response_content = str(answer_result) if answer_result else "I couldn't generate a proper response."
                    
                except Exception as e:
                    logger.error("chat_assistant", f"Answer generation failed: {e}")
                    response_content = self._fallback_answer(message, all_sources)
                
                # Add citations
                citations = []
                for i, source in enumerate(all_sources[:5]):
                    citations.append({
                        'id': i + 1,
                        'title': source.get('title', 'Unknown Source'),
                        'url': source.get('url', ''),
                        'snippet': source.get('content', '')[:200] + "..."
                    })
                
                # Add citations to response
                if citations:
                    response_content += "\n\n**Sources:**\n"
                    for citation in citations:
                        if citation['url']:
                            response_content += f"[{citation['id']}] [{citation['title']}]({citation['url']})\n"
                        else:
                            response_content += f"[{citation['id']}] {citation['title']}\n"
                
                return {
                    'content': response_content,
                    'citations': citations,
                    'metadata': {
                        'type': 'research_answer',
                        'sources_count': len(all_sources),
                        'local_sources': len(local_results or []),
                        'web_sources': len(web_results)
                    }
                }
            else:
                # No sources found, use general knowledge
                return await self._handle_general_conversation(conv_id, message, context, intent)
                
        except Exception as e:
            logger.error("chat_assistant", f"Research question handling failed: {e}")
            return {
                'content': f"⚠️ I had trouble researching that topic: {str(e)}\n\nLet me try to answer based on my general knowledge:\n\n{await self._fallback_general_answer(message)}",
                'metadata': {'type': 'error', 'error': str(e)}
            }

    async def _handle_general_conversation(self, conv_id: str, message: str, context: List[Dict], intent: Dict) -> Dict[str, Any]:
        """Handle general conversation and chat"""
        try:
            # Build conversation context
            context_text = self._build_conversation_context(context)
            
            # Create prompt with conversation context
            system_prompt = """You are a helpful AI assistant in the Personal Factory system. You can:
- Answer questions using your knowledge
- Help users create artifacts (slides, charts, podcasts, etc.) 
- Research topics using web search and local knowledge
- Have natural conversations

Respond in a helpful, conversational tone. Use Markdown formatting when appropriate."""

            conversation_prompt = f"""Previous conversation:
{context_text}

User: {message}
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

**Content Creation:**
- Generate presentations, slides, and decks
- Create detailed reports and briefs
- Build charts and data visualizations
- Produce spreadsheets and data tables

**Research & Analysis:**
- Answer questions using web search and knowledge base
- Research topics and provide citations
- Analyze data and trends

**Media Production:**
- Create podcasts and audio content
- Generate narrated video presentations
- Combine slides with audio

**Natural Conversation:**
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

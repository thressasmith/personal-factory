# app/chat_handlers.py - Simple chat request handlers
from typing import Dict, Any, List
from app.chat_utils import ChatUtils
from app.services.compose_service import run_compose
from rag.retriever import retrieve
from agents.web_enrich import build_web_context_multi
from agents.generate import generate_answer

class ChatHandlers:
    """Simple handlers for different chat intents"""
    
    @staticmethod
    def handle_greeting(message: str) -> Dict[str, Any]:
        """Handle greeting messages"""
        return {
            'content': """Hello! I'm your Personal Factory AI assistant. How can I help you today? 

I can:
- 🔍 Research topics and answer questions  
- 📝 Create presentations and documents
- 📊 Generate charts and data analysis
- 🎵 Produce podcasts and videos
- 💭 Have conversations about any topic

What would you like to work on?""",
            'intent': 'greeting'
        }
    
    @staticmethod  
    def handle_research(message: str) -> Dict[str, Any]:
        """Handle research questions"""
        try:
            # Get local knowledge
            local_results = retrieve(message, k=3)
            
            # Try web search for recent info
            web_results = []
            try:
                web_context = build_web_context_multi([message], max_pages=2)
                if web_context:
                    web_results = web_context.get('sources', [])
            except:
                pass
            
            # Combine sources
            all_sources = (local_results or []) + web_results
            
            if all_sources:
                # Generate answer with sources
                context_text = "\n\n".join([
                    f"Source: {src.get('title', 'Unknown')}\n{src.get('content', '')[:300]}..."
                    for src in all_sources[:3]
                ])
                
                prompt = f"Answer this question based on the sources: {message}\n\nSources:\n{context_text}"
                
                try:
                    answer = generate_answer(prompt, context=all_sources[:3])
                    if hasattr(answer, 'summary'):
                        content = answer.summary
                    else:
                        content = str(answer)
                except:
                    content = f"Based on available sources: {context_text[:500]}..."
                
                # Add source links
                if web_results:
                    content += "\n\n**Sources:**"
                    for i, source in enumerate(web_results[:3]):
                        url = source.get('url', '')
                        title = source.get('title', f'Source {i+1}')
                        if url:
                            content += f"\n- [{title}]({url})"
                
                return {
                    'content': content,
                    'intent': 'research',
                    'sources': all_sources[:3]
                }
            else:
                return {
                    'content': f"I don't have specific information about '{message}' in my knowledge base. Could you provide more context or try a different question?",
                    'intent': 'research'
                }
                
        except Exception as e:
            return {
                'content': f"I had trouble researching that topic. Let me know if you'd like to try a different approach!",
                'intent': 'research',
                'error': str(e)
            }
    
    @staticmethod
    def handle_creation(message: str, intent: str) -> Dict[str, Any]:
        """Handle artifact creation requests"""
        try:
            topic = ChatUtils.extract_topic(message)
            
            # Determine output type based on intent
            if intent == 'create_slides':
                outputs = ['brief', 'slides']
            elif intent == 'create_chart':
                outputs = ['brief', 'chart']
            elif intent == 'create_podcast':
                outputs = ['brief', 'podcast']
            elif intent == 'create_document':
                outputs = ['brief']
            else:
                outputs = ['brief', 'slides']  # Default
            
            # Run compose
            result = run_compose(topic=topic, outputs=outputs)
            
            if result.get('ok'):
                artifacts = result.get('artifacts', [])
                content = f"I've created content about **{topic}**!"
                
                return {
                    'content': ChatUtils.format_response(content, artifacts),
                    'intent': intent,
                    'artifacts': artifacts,
                    'topic': topic
                }
            else:
                return {
                    'content': f"I had trouble creating content about '{topic}'. Would you like me to try a different approach?",
                    'intent': intent,
                    'error': 'compose_failed'
                }
                
        except Exception as e:
            return {
                'content': f"I encountered an error while creating your content. Let me know if you'd like to try again!",
                'intent': intent,
                'error': str(e)
            }
    
    @staticmethod
    def handle_general(message: str) -> Dict[str, Any]:
        """Handle general conversation"""
        # Simple conversational responses
        if any(word in message.lower() for word in ['thank', 'thanks']):
            content = "You're welcome! Is there anything else I can help you with?"
        elif any(word in message.lower() for word in ['help', 'what can you do']):
            content = """I can help you with:

**Content Creation:** Presentations, documents, charts, podcasts, videos
**Research:** Answer questions, find information, analyze topics  
**Conversation:** Discuss ideas, brainstorm, provide explanations

Just ask me naturally! For example:
- "Create a presentation about climate change"
- "What are the benefits of renewable energy?"  
- "Make me a podcast about productivity tips"

What would you like to explore?"""
        else:
            content = f"I understand you're asking about: \"{message}\"\n\nI'm here to help! Could you let me know what specific task you'd like assistance with? I can research topics, create content, or just chat about whatever interests you."
        
        return {
            'content': content,
            'intent': 'general'
        }

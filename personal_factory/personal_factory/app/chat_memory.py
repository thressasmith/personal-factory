# app/chat_memory.py - Chat memory system with vector embeddings
import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path

from rag.store import get_chroma_client
from app.chat_models import get_messages, get_conversation
from app.observability import logger

class ChatMemory:
    def __init__(self):
        self.collection_name = "chat_memory"
        self.max_short_term_messages = 20
        self.embedding_batch_size = 50
        self.relevance_threshold = 0.7
        
        # Initialize the chat memory collection
        self._init_collection()
    
    def _init_collection(self):
        """Initialize ChromaDB collection for chat memory"""
        try:
            client = get_chroma_client()
            
            # Create or get collection
            try:
                self.collection = client.get_collection(self.collection_name)
            except:
                self.collection = client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Long-term chat conversation memory"}
                )
                
            logger.info("chat_memory", f"Initialized collection: {self.collection_name}")
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to initialize collection: {e}")
            self.collection = None
    
    def store_conversation_turn(self, conv_id: str, user_message: str, assistant_response: str, metadata: Dict = None):
        """Store a conversation turn in long-term memory"""
        if not self.collection:
            return
            
        try:
            # Create a combined document representing the conversation turn
            turn_text = f"User: {user_message}\nAssistant: {assistant_response}"
            
            # Create document metadata
            doc_metadata = {
                "conv_id": conv_id,
                "timestamp": int(time.time()),
                "user_message": user_message[:500],  # Truncate for metadata
                "assistant_response": assistant_response[:500],
                "type": "conversation_turn"
            }
            
            if metadata:
                doc_metadata.update(metadata)
            
            # Generate unique ID for this turn
            turn_id = f"turn_{conv_id}_{int(time.time())}"
            
            # Add to vector store
            self.collection.add(
                documents=[turn_text],
                metadatas=[doc_metadata],
                ids=[turn_id]
            )
            
            logger.debug("chat_memory", f"Stored conversation turn for {conv_id}")
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to store conversation turn: {e}")
    
    def retrieve_relevant_memory(self, conv_id: str, current_query: str, k: int = 5) -> List[Dict]:
        """Retrieve relevant past conversation turns for context"""
        if not self.collection:
            return []
            
        try:
            # Search for relevant past conversations
            results = self.collection.query(
                query_texts=[current_query],
                n_results=k * 2,  # Get more results to filter by conversation
                where={"conv_id": conv_id}  # Only from this conversation
            )
            
            relevant_memories = []
            
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    metadata = results['metadatas'][0][i]
                    distance = results['distances'][0][i] if results.get('distances') else 0
                    
                    # Filter by relevance threshold
                    if distance < self.relevance_threshold:
                        relevant_memories.append({
                            'content': doc,
                            'metadata': metadata,
                            'relevance_score': 1 - distance,
                            'timestamp': metadata.get('timestamp', 0)
                        })
            
            # Sort by relevance and timestamp
            relevant_memories.sort(key=lambda x: (x['relevance_score'], x['timestamp']), reverse=True)
            
            return relevant_memories[:k]
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to retrieve relevant memory: {e}")
            return []
    
    def get_conversation_context(self, conv_id: str, current_query: str) -> Dict[str, Any]:
        """Get comprehensive conversation context combining short-term and long-term memory"""
        try:
            # Get short-term memory (recent messages)
            recent_messages = get_messages(conv_id, limit=self.max_short_term_messages)
            
            # Get long-term memory (relevant past conversations)
            relevant_memories = self.retrieve_relevant_memory(conv_id, current_query, k=5)
            
            # Get conversation metadata
            conversation = get_conversation(conv_id)
            
            return {
                'conversation_info': conversation,
                'recent_messages': recent_messages,
                'relevant_memories': relevant_memories,
                'context_summary': self._create_context_summary(recent_messages, relevant_memories)
            }
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to get conversation context: {e}")
            return {
                'conversation_info': None,
                'recent_messages': [],
                'relevant_memories': [],
                'context_summary': ""
            }
    
    def _create_context_summary(self, recent_messages: List[Dict], relevant_memories: List[Dict]) -> str:
        """Create a concise context summary for the AI model"""
        summary_parts = []
        
        # Add conversation flow summary
        if recent_messages:
            summary_parts.append("Recent conversation:")
            for msg in recent_messages[-5:]:  # Last 5 messages
                role = msg['role'].title()
                content = msg['content'][:100] + "..." if len(msg['content']) > 100 else msg['content']
                summary_parts.append(f"{role}: {content}")
        
        # Add relevant past context
        if relevant_memories:
            summary_parts.append("\nRelevant past discussion:")
            for memory in relevant_memories[:3]:  # Top 3 relevant memories
                content = memory['content'][:150] + "..." if len(memory['content']) > 150 else memory['content']
                summary_parts.append(f"Previously: {content}")
        
        return "\n".join(summary_parts)
    
    def index_conversation_history(self, conv_id: str):
        """Index an entire conversation history into long-term memory"""
        if not self.collection:
            return
            
        try:
            messages = get_messages(conv_id)
            
            # Group messages into conversation turns (user + assistant pairs)
            turns = []
            current_turn = {}
            
            for msg in messages:
                if msg['role'] == 'user':
                    if current_turn and 'user_message' in current_turn:
                        # Save previous turn if complete
                        if 'assistant_response' in current_turn:
                            turns.append(current_turn)
                        current_turn = {}
                    current_turn['user_message'] = msg['content']
                    current_turn['user_timestamp'] = msg['created_at']
                    
                elif msg['role'] == 'assistant' and 'user_message' in current_turn:
                    current_turn['assistant_response'] = msg['content']
                    current_turn['assistant_timestamp'] = msg['created_at']
                    turns.append(current_turn)
                    current_turn = {}
            
            # Index all complete turns
            for turn in turns:
                if 'user_message' in turn and 'assistant_response' in turn:
                    self.store_conversation_turn(
                        conv_id,
                        turn['user_message'],
                        turn['assistant_response'],
                        {
                            'indexed_timestamp': int(time.time()),
                            'original_timestamp': turn.get('user_timestamp', 0)
                        }
                    )
            
            logger.info("chat_memory", f"Indexed {len(turns)} conversation turns for {conv_id}")
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to index conversation history: {e}")
    
    def search_all_conversations(self, query: str, k: int = 10) -> List[Dict]:
        """Search across all conversation memories"""
        if not self.collection:
            return []
            
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=k
            )
            
            search_results = []
            
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    metadata = results['metadatas'][0][i]
                    distance = results['distances'][0][i] if results.get('distances') else 0
                    
                    search_results.append({
                        'content': doc,
                        'conv_id': metadata.get('conv_id'),
                        'timestamp': metadata.get('timestamp', 0),
                        'relevance_score': 1 - distance,
                        'metadata': metadata
                    })
            
            return search_results
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to search conversations: {e}")
            return []
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get statistics about the chat memory system"""
        if not self.collection:
            return {"error": "Memory system not initialized"}
            
        try:
            # Get collection info
            count = self.collection.count()
            
            # Get conversations with memory
            all_docs = self.collection.get()
            conv_ids = set()
            if all_docs['metadatas']:
                for metadata in all_docs['metadatas']:
                    if metadata.get('conv_id'):
                        conv_ids.add(metadata['conv_id'])
            
            return {
                "total_memory_entries": count,
                "conversations_with_memory": len(conv_ids),
                "collection_name": self.collection_name,
                "memory_status": "active"
            }
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to get memory stats: {e}")
            return {"error": str(e)}
    
    def cleanup_old_memories(self, days_old: int = 90):
        """Clean up old memory entries"""
        if not self.collection:
            return
            
        try:
            cutoff_timestamp = int(time.time()) - (days_old * 24 * 60 * 60)
            
            # Get all documents
            all_docs = self.collection.get()
            
            # Find old documents
            old_ids = []
            if all_docs['metadatas']:
                for i, metadata in enumerate(all_docs['metadatas']):
                    timestamp = metadata.get('timestamp', 0)
                    if timestamp < cutoff_timestamp:
                        old_ids.append(all_docs['ids'][i])
            
            # Delete old documents
            if old_ids:
                self.collection.delete(ids=old_ids)
                logger.info("chat_memory", f"Cleaned up {len(old_ids)} old memory entries")
            
        except Exception as e:
            logger.error("chat_memory", f"Failed to cleanup old memories: {e}")

# Global chat memory instance
chat_memory = ChatMemory()

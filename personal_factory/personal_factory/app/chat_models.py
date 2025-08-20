# app/chat_models.py - Chat data models and database operations
import sqlite3
import json
import time
import uuid
import os
from typing import List, Dict, Any, Optional
from pathlib import Path

DB = os.getenv("DB_PATH", "data/velvet.db")

def get_chat_db():
    """Get database connection with row factory for chat operations"""
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_chat_db():
    """Initialize chat tables"""
    with get_chat_db() as c:
        # Conversations table
        c.execute("""
            CREATE TABLE IF NOT EXISTS conversations(
                id TEXT PRIMARY KEY,
                title TEXT,
                created_at INTEGER,
                updated_at INTEGER,
                pinned INTEGER DEFAULT 0,
                metadata TEXT DEFAULT '{}'
            )
        """)
        
        # Messages table
        c.execute("""
            CREATE TABLE IF NOT EXISTS messages(
                id TEXT PRIMARY KEY,
                conv_id TEXT,
                role TEXT,     -- "user", "assistant", "system"
                content TEXT,
                created_at INTEGER,
                metadata TEXT DEFAULT '{}',
                FOREIGN KEY (conv_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes for performance
        c.execute("CREATE INDEX IF NOT EXISTS idx_messages_conv_id ON messages(conv_id)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_conversations_updated_at ON conversations(updated_at)")

# Chat conversation operations
def create_conversation(title: str = None) -> str:
    """Create a new conversation and return its ID"""
    conv_id = str(uuid.uuid4())
    now = int(time.time())
    
    if not title:
        title = "New Chat"
    
    with get_chat_db() as c:
        c.execute("""
            INSERT INTO conversations(id, title, created_at, updated_at)
            VALUES(?, ?, ?, ?)
        """, (conv_id, title, now, now))
    
    return conv_id

def get_conversation(conv_id: str) -> Optional[Dict]:
    """Get conversation by ID"""
    with get_chat_db() as c:
        result = c.execute("""
            SELECT * FROM conversations WHERE id = ?
        """, (conv_id,)).fetchone()
        
        if result:
            return dict(result)
    return None

def list_conversations(limit: int = 50) -> List[Dict]:
    """List all conversations ordered by most recent"""
    with get_chat_db() as c:
        results = c.execute("""
            SELECT c.*, COUNT(m.id) as message_count,
                   MAX(m.created_at) as last_message_at
            FROM conversations c
            LEFT JOIN messages m ON c.id = m.conv_id
            GROUP BY c.id
            ORDER BY c.updated_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
        
        return [dict(row) for row in results]

def update_conversation_title(conv_id: str, title: str) -> bool:
    """Update conversation title"""
    with get_chat_db() as c:
        result = c.execute("""
            UPDATE conversations 
            SET title = ?, updated_at = ?
            WHERE id = ?
        """, (title, int(time.time()), conv_id))
        
        return result.rowcount > 0

def update_conversation_timestamp(conv_id: str):
    """Update conversation's updated_at timestamp"""
    with get_chat_db() as c:
        c.execute("""
            UPDATE conversations 
            SET updated_at = ?
            WHERE id = ?
        """, (int(time.time()), conv_id))

def delete_conversation(conv_id: str) -> bool:
    """Delete conversation and all its messages"""
    with get_chat_db() as c:
        # Delete messages first (though CASCADE should handle this)
        c.execute("DELETE FROM messages WHERE conv_id = ?", (conv_id,))
        
        # Delete conversation
        result = c.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        
        return result.rowcount > 0

def pin_conversation(conv_id: str, pinned: bool = True) -> bool:
    """Pin or unpin a conversation"""
    with get_chat_db() as c:
        result = c.execute("""
            UPDATE conversations 
            SET pinned = ?, updated_at = ?
            WHERE id = ?
        """, (1 if pinned else 0, int(time.time()), conv_id))
        
        return result.rowcount > 0

# Message operations
def add_message(conv_id: str, role: str, content: str, metadata: Dict = None) -> str:
    """Add a message to a conversation"""
    message_id = str(uuid.uuid4())
    now = int(time.time())
    metadata_json = json.dumps(metadata or {})
    
    with get_chat_db() as c:
        c.execute("""
            INSERT INTO messages(id, conv_id, role, content, created_at, metadata)
            VALUES(?, ?, ?, ?, ?, ?)
        """, (message_id, conv_id, role, content, now, metadata_json))
    
    # Update conversation timestamp
    update_conversation_timestamp(conv_id)
    
    return message_id

def get_messages(conv_id: str, limit: int = None) -> List[Dict]:
    """Get all messages for a conversation"""
    with get_chat_db() as c:
        if limit:
            query = """
                SELECT * FROM messages 
                WHERE conv_id = ? 
                ORDER BY created_at DESC
                LIMIT ?
            """
            results = c.execute(query, (conv_id, limit)).fetchall()
        else:
            query = """
                SELECT * FROM messages 
                WHERE conv_id = ? 
                ORDER BY created_at ASC
            """
            results = c.execute(query, (conv_id,)).fetchall()
        
        messages = []
        for row in results:
            msg = dict(row)
            try:
                msg['metadata'] = json.loads(msg['metadata'])
            except:
                msg['metadata'] = {}
            messages.append(msg)
        
        # If we limited and reversed, reverse back to chronological order
        if limit:
            messages.reverse()
            
        return messages

def get_recent_messages(conv_id: str, count: int = 20) -> List[Dict]:
    """Get the most recent N messages for context"""
    with get_chat_db() as c:
        results = c.execute("""
            SELECT * FROM messages 
            WHERE conv_id = ? 
            ORDER BY created_at DESC
            LIMIT ?
        """, (conv_id, count)).fetchall()
        
        messages = []
        for row in reversed(results):  # Reverse to get chronological order
            msg = dict(row)
            try:
                msg['metadata'] = json.loads(msg['metadata'])
            except:
                msg['metadata'] = {}
            messages.append(msg)
            
        return messages

def update_message(message_id: str, content: str) -> bool:
    """Update message content"""
    with get_chat_db() as c:
        result = c.execute("""
            UPDATE messages 
            SET content = ?
            WHERE id = ?
        """, (content, message_id))
        
        return result.rowcount > 0

def delete_message(message_id: str) -> bool:
    """Delete a message"""
    with get_chat_db() as c:
        result = c.execute("DELETE FROM messages WHERE id = ?", (message_id,))
        return result.rowcount > 0

def search_messages(query: str, limit: int = 50) -> List[Dict]:
    """Search messages across all conversations"""
    with get_chat_db() as c:
        # Simple text search - could be enhanced with FTS
        results = c.execute("""
            SELECT m.*, c.title as conv_title
            FROM messages m
            JOIN conversations c ON m.conv_id = c.id
            WHERE m.content LIKE ? OR c.title LIKE ?
            ORDER BY m.created_at DESC
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", limit)).fetchall()
        
        messages = []
        for row in results:
            msg = dict(row)
            try:
                msg['metadata'] = json.loads(msg['metadata'])
            except:
                msg['metadata'] = {}
            messages.append(msg)
            
        return messages

def get_conversation_stats() -> Dict:
    """Get chat statistics"""
    with get_chat_db() as c:
        conv_count = c.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        msg_count = c.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        
        # Average messages per conversation
        avg_result = c.execute("""
            SELECT AVG(msg_count) FROM (
                SELECT COUNT(*) as msg_count 
                FROM messages 
                GROUP BY conv_id
            )
        """).fetchone()
        avg_msgs = avg_result[0] if avg_result[0] else 0
        
        return {
            "total_conversations": conv_count,
            "total_messages": msg_count,
            "avg_messages_per_conversation": round(avg_msgs, 1)
        }

# Auto-generate conversation titles
def auto_generate_title(conv_id: str) -> str:
    """Generate a title based on the first few messages"""
    messages = get_messages(conv_id, limit=3)
    
    if not messages:
        return "Empty Chat"
    
    # Get the first user message
    first_user_msg = None
    for msg in messages:
        if msg['role'] == 'user':
            first_user_msg = msg['content']
            break
    
    if not first_user_msg:
        return "New Chat"
    
    # Extract title from first message
    title = first_user_msg.strip()
    
    # Truncate and clean
    if len(title) > 50:
        title = title[:47] + "..."
    
    # Remove newlines and extra spaces
    title = " ".join(title.split())
    
    # Basic topic extraction
    if any(word in title.lower() for word in ['explain', 'what is', 'how to', 'help me']):
        # Extract the main topic
        for phrase in ['explain ', 'what is ', 'how to ', 'help me ']:
            if phrase in title.lower():
                topic = title.lower().split(phrase)[1].split('.')[0].split('?')[0]
                if topic:
                    title = f"Help with {topic.strip().title()}"
                break
    
    return title or "New Chat"

# Initialize on import
init_chat_db()

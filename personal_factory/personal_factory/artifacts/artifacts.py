import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import hashlib
import os
import shutil

from .previews import create_preview

# Database setup
DB_PATH = "artifacts.db"

def init_db():
    """Initialize the artifacts database"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS artifacts (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            type TEXT NOT NULL,
            path TEXT NOT NULL,
            preview_path TEXT,
            created_at TEXT NOT NULL,
            pack TEXT,
            inputs_json TEXT,
            sources_json TEXT,
            version INTEGER DEFAULT 1,
            hash TEXT,
            tags_json TEXT
        )
    """)
    conn.commit()
    conn.close()

def generate_slug(title: str) -> str:
    """Generate a URL-friendly slug from title"""
    import re
    slug = re.sub(r'[^\w\s-]', '', title.lower())
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug.strip('-')

def calculate_file_hash(filepath: Path) -> str:
    """Calculate SHA-256 hash of file contents"""
    if not filepath.exists():
        return ""
    
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()

def register_artifact(meta: Dict[str, Any]) -> Dict[str, Any]:
    """
    Register a new artifact in the database
    
    Args:
        meta: Dictionary with artifact metadata
    
    Returns:
        Dict with artifact information including generated ID
    """
    init_db()
    
    # Generate ID
    artifact_id = str(uuid.uuid4())
    
    # Required fields
    title = meta.get('title', 'Untitled')
    artifact_type = meta.get('type', 'unknown')
    path = meta.get('path', '')
    
    # Optional fields
    pack = meta.get('pack', None)
    inputs_json = json.dumps(meta.get('inputs', {}))
    sources_json = json.dumps(meta.get('sources', []))
    tags_json = json.dumps(meta.get('tags', []))
    
    # Calculate hash
    file_hash = calculate_file_hash(Path(path)) if path else ""
    
    # Handle versioning
    slug = generate_slug(title)
    version = get_next_version(slug)
    
    # Create preview
    preview_path = ""
    if path and Path(path).exists():
        try:
            preview_path = create_preview(Path(path), artifact_type)
        except Exception as e:
            print(f"Warning: Could not create preview for {path}: {e}")
    
    # Insert into database
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO artifacts 
        (id, title, type, path, preview_path, created_at, pack, inputs_json, sources_json, version, hash, tags_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        artifact_id, title, artifact_type, str(path), str(preview_path),
        datetime.now().isoformat(), pack, inputs_json, sources_json, 
        version, file_hash, tags_json
    ))
    conn.commit()
    conn.close()
    
    return {
        'id': artifact_id,
        'title': title,
        'type': artifact_type,
        'path': str(path),
        'preview_path': str(preview_path),
        'version': version,
        'hash': file_hash
    }

def get_next_version(slug: str) -> int:
    """Get the next version number for a given slug"""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("""
        SELECT MAX(version) FROM artifacts WHERE title LIKE ?
    """, (f"{slug}%",))
    result = cursor.fetchone()
    conn.close()
    
    return (result[0] or 0) + 1

def list_artifacts(filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    """
    List artifacts with optional filters
    
    Args:
        filters: Optional dict with filter criteria (pack, type, etc.)
    
    Returns:
        List of artifact dictionaries
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Enable dict-like access
    
    query = "SELECT * FROM artifacts"
    params = []
    
    if filters:
        conditions = []
        if 'pack' in filters:
            conditions.append("pack = ?")
            params.append(filters['pack'])
        if 'type' in filters:
            conditions.append("type = ?")
            params.append(filters['type'])
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
    
    query += " ORDER BY created_at DESC"
    
    cursor = conn.execute(query, params)
    artifacts = []
    
    for row in cursor.fetchall():
        artifact = dict(row)
        # Parse JSON fields
        artifact['inputs'] = json.loads(artifact['inputs_json'] or '{}')
        artifact['sources'] = json.loads(artifact['sources_json'] or '[]')
        artifact['tags'] = json.loads(artifact['tags_json'] or '[]')
        
        # Remove raw JSON fields
        del artifact['inputs_json']
        del artifact['sources_json'] 
        del artifact['tags_json']
        
        artifacts.append(artifact)
    
    conn.close()
    return artifacts

def get_artifact(artifact_id: str) -> Optional[Dict[str, Any]]:
    """
    Get a single artifact by ID
    
    Args:
        artifact_id: Artifact ID
    
    Returns:
        Artifact dictionary or None if not found
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    cursor = conn.execute("SELECT * FROM artifacts WHERE id = ?", (artifact_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    artifact = dict(row)
    # Parse JSON fields
    artifact['inputs'] = json.loads(artifact['inputs_json'] or '{}')
    artifact['sources'] = json.loads(artifact['sources_json'] or '[]')
    artifact['tags'] = json.loads(artifact['tags_json'] or '[]')
    
    # Remove raw JSON fields
    del artifact['inputs_json']
    del artifact['sources_json']
    del artifact['tags_json']
    
    return artifact

def action(artifact_id: str, action_name: str) -> Dict[str, Any]:
    """
    Perform an action on an artifact
    
    Args:
        artifact_id: Artifact ID
        action_name: Action to perform (download, duplicate, delete, open_folder, open_in_canva)
    
    Returns:
        Result dictionary
    """
    artifact = get_artifact(artifact_id)
    if not artifact:
        return {"error": "Artifact not found"}
    
    if action_name == "download":
        return handle_download(artifact)
    elif action_name == "duplicate":
        return handle_duplicate(artifact)
    elif action_name == "delete":
        return handle_delete(artifact)
    elif action_name == "open_folder":
        return handle_open_folder(artifact)
    elif action_name == "open_in_canva":
        return handle_open_in_canva(artifact)
    else:
        return {"error": f"Unknown action: {action_name}"}

def handle_download(artifact: Dict[str, Any]) -> Dict[str, Any]:
    """Handle download action"""
    path = Path(artifact['path'])
    if not path.exists():
        return {"error": "File not found"}
    
    return {
        "action": "download",
        "path": str(path),
        "filename": path.name,
        "size": path.stat().st_size
    }

def handle_duplicate(artifact: Dict[str, Any]) -> Dict[str, Any]:
    """Handle duplicate action"""
    # Create a copy of the artifact
    new_meta = {
        'title': f"{artifact['title']} (Copy)",
        'type': artifact['type'],
        'path': artifact['path'],
        'pack': artifact.get('pack'),
        'inputs': artifact.get('inputs', {}),
        'sources': artifact.get('sources', []),
        'tags': artifact.get('tags', [])
    }
    
    new_artifact = register_artifact(new_meta)
    return {"action": "duplicate", "new_id": new_artifact['id']}

def handle_delete(artifact: Dict[str, Any]) -> Dict[str, Any]:
    """Handle delete action"""
    # Delete from database
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM artifacts WHERE id = ?", (artifact['id'],))
    conn.commit()
    conn.close()
    
    # Optionally delete files (be careful!)
    try:
        path = Path(artifact['path'])
        if path.exists():
            path.unlink()
        
        preview_path = artifact.get('preview_path')
        if preview_path and Path(preview_path).exists():
            Path(preview_path).unlink()
    except Exception as e:
        print(f"Warning: Could not delete files: {e}")
    
    return {"action": "delete", "success": True}

def handle_open_folder(artifact: Dict[str, Any]) -> Dict[str, Any]:
    """Handle open folder action"""
    path = Path(artifact['path'])
    folder_path = path.parent if path.exists() else Path("out")
    
    return {
        "action": "open_folder",
        "folder_path": str(folder_path.absolute())
    }

def handle_open_in_canva(artifact: Dict[str, Any]) -> Dict[str, Any]:
    """Handle open in Canva action (stub)"""
    # Check if Canva feature is enabled
    canva_enabled = os.getenv('FEATURE_CANVA', 'off').lower() == 'on'
    
    if not canva_enabled:
        return {"error": "Canva integration is disabled"}
    
    # This would integrate with the Canva API
    return {
        "action": "open_in_canva",
        "message": "Canva integration not implemented yet",
        "artifact_type": artifact['type']
    }

def make_artifact(path: Path, title: str, typ: str, **extra) -> Dict[str, Any]:
    """
    Convenience function to create preview and register artifact
    
    Args:
        path: Path to the artifact file
        title: Artifact title
        typ: Artifact type
        **extra: Additional metadata
    
    Returns:
        Registered artifact info
    """
    meta = {
        'title': title,
        'type': typ,
        'path': str(path),
        **extra
    }
    
    return register_artifact(meta)

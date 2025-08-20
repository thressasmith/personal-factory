"""
FREE-ONLY Version Tracker
Enhanced versioning system for exports and artifacts using only free tools
"""
import os
import json
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import logging
import shutil

logger = logging.getLogger(__name__)

class FreeVersionTracker:
    """Track versions of exports and artifacts using only free tools"""
    
    def __init__(self, db_path: str = "versions.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize the version tracking database"""
        conn = sqlite3.connect(self.db_path)
        
        # Main versions table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS versions (
                id TEXT PRIMARY KEY,
                item_name TEXT NOT NULL,
                item_type TEXT NOT NULL,
                version_number INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                parent_version_id TEXT,
                created_at TEXT NOT NULL,
                metadata_json TEXT,
                changes_json TEXT,
                size_bytes INTEGER,
                cost TEXT DEFAULT 'FREE'
            )
        """)
        
        # Version relationships
        conn.execute("""
            CREATE TABLE IF NOT EXISTS version_relationships (
                id TEXT PRIMARY KEY,
                parent_id TEXT NOT NULL,
                child_id TEXT NOT NULL,
                relationship_type TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (parent_id) REFERENCES versions (id),
                FOREIGN KEY (child_id) REFERENCES versions (id)
            )
        """)
        
        # Version tags
        conn.execute("""
            CREATE TABLE IF NOT EXISTS version_tags (
                id TEXT PRIMARY KEY,
                version_id TEXT NOT NULL,
                tag_name TEXT NOT NULL,
                tag_value TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (version_id) REFERENCES versions (id)
            )
        """)
        
        # Indexes for performance
        conn.execute("CREATE INDEX IF NOT EXISTS idx_versions_name_type ON versions (item_name, item_type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_versions_hash ON versions (content_hash)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_version_tags_version ON version_tags (version_id)")
        
        conn.commit()
        conn.close()
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of file"""
        if not file_path.exists():
            return ""
        
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    
    def detect_changes(self, old_hash: str, new_hash: str, old_path: Path = None, new_path: Path = None) -> Dict[str, Any]:
        """Detect changes between versions using FREE tools"""
        changes = {
            "hash_changed": old_hash != new_hash,
            "timestamp": datetime.now().isoformat(),
            "change_type": "unknown"
        }
        
        if old_hash == new_hash:
            changes["change_type"] = "no_change"
            return changes
        
        # Basic change detection
        if old_path and new_path and old_path.exists() and new_path.exists():
            old_size = old_path.stat().st_size
            new_size = new_path.stat().st_size
            
            changes.update({
                "size_change": new_size - old_size,
                "size_change_percent": ((new_size - old_size) / old_size * 100) if old_size > 0 else 0
            })
            
            if new_size > old_size * 1.1:
                changes["change_type"] = "major_addition"
            elif new_size < old_size * 0.9:
                changes["change_type"] = "major_reduction"
            else:
                changes["change_type"] = "modification"
        
        return changes
    
    def create_version(
        self,
        item_name: str,
        item_type: str,
        file_path: Path,
        metadata: Dict[str, Any] = None,
        parent_version_id: str = None,
        tags: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """
        Create a new version entry using FREE tools
        
        Args:
            item_name: Name of the item being versioned
            item_type: Type of item (export, artifact, etc.)
            file_path: Path to the file
            metadata: Additional metadata
            parent_version_id: ID of parent version
            tags: Tags for this version
        """
        try:
            if not file_path.exists():
                return {"success": False, "error": "File does not exist"}
            
            # Calculate hash and size
            content_hash = self.calculate_file_hash(file_path)
            file_size = file_path.stat().st_size
            
            # Check if this exact version already exists
            existing = self.find_version_by_hash(content_hash)
            if existing:
                logger.info(f"Version with hash {content_hash[:8]} already exists")
                return {
                    "success": True,
                    "version_id": existing["id"],
                    "message": "Version already exists",
                    "is_duplicate": True
                }
            
            # Get next version number
            version_number = self.get_next_version_number(item_name, item_type)
            
            # Generate version ID
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            version_id = f"{item_type}_{item_name}_{version_number}_{timestamp}_{content_hash[:8]}"
            version_id = version_id.replace(" ", "_").replace("/", "_")
            
            # Detect changes from parent
            changes = {}
            if parent_version_id:
                parent = self.get_version(parent_version_id)
                if parent:
                    changes = self.detect_changes(
                        parent["content_hash"], content_hash,
                        Path(parent["file_path"]), file_path
                    )
            
            # Store version
            now = datetime.now().isoformat()
            metadata = metadata or {}
            
            conn = sqlite3.connect(self.db_path)
            conn.execute("""
                INSERT INTO versions 
                (id, item_name, item_type, version_number, file_path, content_hash,
                 parent_version_id, created_at, metadata_json, changes_json, size_bytes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                version_id, item_name, item_type, version_number, str(file_path),
                content_hash, parent_version_id, now, json.dumps(metadata),
                json.dumps(changes), file_size
            ))
            
            # Add tags
            if tags:
                for tag_name, tag_value in tags.items():
                    tag_id = f"{version_id}_{tag_name}_{datetime.now().timestamp()}"
                    conn.execute("""
                        INSERT INTO version_tags (id, version_id, tag_name, tag_value, created_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (tag_id, version_id, tag_name, tag_value, now))
            
            # Create relationship with parent
            if parent_version_id:
                rel_id = f"rel_{parent_version_id}_{version_id}"
                conn.execute("""
                    INSERT INTO version_relationships 
                    (id, parent_id, child_id, relationship_type, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (rel_id, parent_version_id, version_id, "successor", now))
            
            conn.commit()
            conn.close()
            
            logger.info(f"FREE version created: {version_id} (v{version_number})")
            
            return {
                "success": True,
                "version_id": version_id,
                "version_number": version_number,
                "content_hash": content_hash,
                "file_size": file_size,
                "changes": changes,
                "cost": "FREE"
            }
            
        except Exception as e:
            logger.error(f"Version creation failed: {e}")
            return {"success": False, "error": str(e)}
    
    def get_next_version_number(self, item_name: str, item_type: str) -> int:
        """Get the next version number for an item"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("""
            SELECT MAX(version_number) FROM versions 
            WHERE item_name = ? AND item_type = ?
        """, (item_name, item_type))
        result = cursor.fetchone()
        conn.close()
        
        return (result[0] or 0) + 1
    
    def get_version(self, version_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific version by ID"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        cursor = conn.execute("SELECT * FROM versions WHERE id = ?", (version_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return None
        
        version = dict(row)
        version['metadata'] = json.loads(version['metadata_json'] or '{}')
        version['changes'] = json.loads(version['changes_json'] or '{}')
        
        # Get tags
        cursor = conn.execute("""
            SELECT tag_name, tag_value FROM version_tags WHERE version_id = ?
        """, (version_id,))
        version['tags'] = {row[0]: row[1] for row in cursor.fetchall()}
        
        conn.close()
        return version
    
    def find_version_by_hash(self, content_hash: str) -> Optional[Dict[str, Any]]:
        """Find a version by its content hash"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        cursor = conn.execute("SELECT * FROM versions WHERE content_hash = ? LIMIT 1", (content_hash,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            version = dict(row)
            version['metadata'] = json.loads(version['metadata_json'] or '{}')
            version['changes'] = json.loads(version['changes_json'] or '{}')
            return version
        
        return None
    
    def list_versions(
        self, 
        item_name: str = None, 
        item_type: str = None, 
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List versions with optional filtering"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        query = "SELECT * FROM versions"
        params = []
        conditions = []
        
        if item_name:
            conditions.append("item_name = ?")
            params.append(item_name)
        
        if item_type:
            conditions.append("item_type = ?")
            params.append(item_type)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor = conn.execute(query, params)
        versions = []
        
        for row in cursor.fetchall():
            version = dict(row)
            version['metadata'] = json.loads(version['metadata_json'] or '{}')
            version['changes'] = json.loads(version['changes_json'] or '{}')
            versions.append(version)
        
        conn.close()
        return versions
    
    def get_version_history(self, item_name: str, item_type: str) -> List[Dict[str, Any]]:
        """Get complete version history for an item"""
        versions = self.list_versions(item_name, item_type, limit=1000)
        
        # Build version tree
        version_map = {v["id"]: v for v in versions}
        
        # Add children to each version
        for version in versions:
            version["children"] = []
            version["is_latest"] = False
        
        # Build relationships
        for version in versions:
            if version["parent_version_id"] and version["parent_version_id"] in version_map:
                parent = version_map[version["parent_version_id"]]
                parent["children"].append(version["id"])
        
        # Mark latest version
        if versions:
            versions[0]["is_latest"] = True
        
        return versions
    
    def compare_versions(self, version_id_1: str, version_id_2: str) -> Dict[str, Any]:
        """Compare two versions using FREE tools"""
        v1 = self.get_version(version_id_1)
        v2 = self.get_version(version_id_2)
        
        if not v1 or not v2:
            return {"error": "One or both versions not found"}
        
        comparison = {
            "version_1": {
                "id": v1["id"],
                "version_number": v1["version_number"],
                "created_at": v1["created_at"],
                "size_bytes": v1["size_bytes"],
                "hash": v1["content_hash"]
            },
            "version_2": {
                "id": v2["id"],
                "version_number": v2["version_number"],
                "created_at": v2["created_at"],
                "size_bytes": v2["size_bytes"],
                "hash": v2["content_hash"]
            },
            "differences": {
                "hash_different": v1["content_hash"] != v2["content_hash"],
                "size_difference": v2["size_bytes"] - v1["size_bytes"],
                "time_difference": v2["created_at"] > v1["created_at"],
                "version_difference": v2["version_number"] - v1["version_number"]
            },
            "cost": "FREE"
        }
        
        # File-level comparison if both files exist
        path1, path2 = Path(v1["file_path"]), Path(v2["file_path"])
        if path1.exists() and path2.exists():
            try:
                # Basic file comparison
                comparison["files_exist"] = True
                comparison["file_comparison"] = self.compare_files_basic(path1, path2)
            except Exception as e:
                comparison["file_comparison_error"] = str(e)
        
        return comparison
    
    def compare_files_basic(self, file1: Path, file2: Path) -> Dict[str, Any]:
        """Basic file comparison using FREE tools"""
        comparison = {
            "size_1": file1.stat().st_size,
            "size_2": file2.stat().st_size,
            "modified_1": datetime.fromtimestamp(file1.stat().st_mtime).isoformat(),
            "modified_2": datetime.fromtimestamp(file2.stat().st_mtime).isoformat()
        }
        
        # For text files, do line-by-line comparison
        text_extensions = {'.txt', '.md', '.json', '.csv', '.html', '.py', '.js'}
        if file1.suffix.lower() in text_extensions and file2.suffix.lower() in text_extensions:
            try:
                with open(file1, 'r', encoding='utf-8') as f1, open(file2, 'r', encoding='utf-8') as f2:
                    lines1 = f1.readlines()
                    lines2 = f2.readlines()
                    
                    comparison.update({
                        "lines_1": len(lines1),
                        "lines_2": len(lines2),
                        "lines_added": max(0, len(lines2) - len(lines1)),
                        "lines_removed": max(0, len(lines1) - len(lines2)),
                        "is_text_file": True
                    })
            except Exception:
                comparison["text_comparison_failed"] = True
        
        return comparison
    
    def create_backup_version(self, version_id: str, backup_dir: str = "backups") -> Dict[str, Any]:
        """Create a backup of a version using FREE tools"""
        try:
            version = self.get_version(version_id)
            if not version:
                return {"success": False, "error": "Version not found"}
            
            source_path = Path(version["file_path"])
            if not source_path.exists():
                return {"success": False, "error": "Source file not found"}
            
            # Create backup directory
            backup_path = Path(backup_dir)
            backup_path.mkdir(parents=True, exist_ok=True)
            
            # Generate backup filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{version['item_name']}_v{version['version_number']}_{timestamp}{source_path.suffix}"
            backup_file_path = backup_path / backup_filename
            
            # Copy file
            shutil.copy2(source_path, backup_file_path)
            
            # Create backup metadata
            metadata = {
                "original_version_id": version_id,
                "original_path": str(source_path),
                "backup_created_at": datetime.now().isoformat(),
                "backup_reason": "manual_backup"
            }
            
            metadata_path = backup_file_path.with_suffix('.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            return {
                "success": True,
                "backup_path": str(backup_file_path),
                "metadata_path": str(metadata_path),
                "cost": "FREE"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get version tracking statistics"""
        conn = sqlite3.connect(self.db_path)
        
        stats = {}
        
        # Total versions
        cursor = conn.execute("SELECT COUNT(*) FROM versions")
        stats["total_versions"] = cursor.fetchone()[0]
        
        # Versions by type
        cursor = conn.execute("SELECT item_type, COUNT(*) FROM versions GROUP BY item_type")
        stats["versions_by_type"] = dict(cursor.fetchall())
        
        # Total storage used
        cursor = conn.execute("SELECT SUM(size_bytes) FROM versions")
        total_bytes = cursor.fetchone()[0] or 0
        stats["total_storage_bytes"] = total_bytes
        stats["total_storage_mb"] = round(total_bytes / (1024 * 1024), 2)
        
        # Most versioned items
        cursor = conn.execute("""
            SELECT item_name, item_type, COUNT(*) as version_count 
            FROM versions 
            GROUP BY item_name, item_type 
            ORDER BY version_count DESC 
            LIMIT 10
        """)
        stats["most_versioned"] = [
            {"name": row[0], "type": row[1], "versions": row[2]}
            for row in cursor.fetchall()
        ]
        
        conn.close()
        
        stats["cost"] = "FREE"
        stats["note"] = "All version tracking using free tools and SQLite"
        
        return stats

# Global instance
free_version_tracker = FreeVersionTracker()

# Convenience functions
def track_version(item_name: str, item_type: str, file_path: Path, **kwargs) -> Dict[str, Any]:
    """Track a new version using FREE tools"""
    return free_version_tracker.create_version(item_name, item_type, file_path, **kwargs)

def get_version_history_free(item_name: str, item_type: str) -> List[Dict[str, Any]]:
    """Get version history using FREE tools"""
    return free_version_tracker.get_version_history(item_name, item_type)

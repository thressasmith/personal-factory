# app/models.py
import sqlite3, json, time, os
from pathlib import Path

# Ensure data directory exists
data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

DB = os.getenv("DB_PATH", "data/velvet.db")

def db():
    """Get database connection with row factory"""
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    with db() as c:
        # Check if tags column exists and add it if not
        try:
            c.execute("SELECT tags FROM runs LIMIT 1")
        except:
            # Add tags column to existing table
            try:
                c.execute("ALTER TABLE runs ADD COLUMN tags TEXT DEFAULT '[]'")
                print("Added tags column to runs table")
            except:
                pass  # Column might already exist
        c.execute("""CREATE TABLE IF NOT EXISTS projects(
            id TEXT PRIMARY KEY, 
            name TEXT, 
            created_at INTEGER
        )""")
        
        c.execute("""CREATE TABLE IF NOT EXISTS runs(
            id TEXT PRIMARY KEY, 
            project_id TEXT, 
            query TEXT, 
            plan_json TEXT,
            result_json TEXT, 
            created_at INTEGER, 
            pinned INTEGER DEFAULT 0,
            tags TEXT DEFAULT '[]'
        )""")
        
        c.execute("""CREATE TABLE IF NOT EXISTS shares(
            token TEXT PRIMARY KEY, 
            payload TEXT, 
            expires_at INTEGER
        )""")
        
        c.execute("""CREATE TABLE IF NOT EXISTS presets(
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            outputs TEXT NOT NULL,
            settings_json TEXT DEFAULT '{}',
            created_at INTEGER,
            usage_count INTEGER DEFAULT 0
        )""")
        
        # Ensure default project exists
        c.execute("INSERT OR IGNORE INTO projects(id,name,created_at) VALUES(?,?,?)", 
                 ("default", "My Project", int(time.time())))
        
        # Add default presets if they don't exist
        default_presets = [
            ("quick_brief", "Quick Brief", "Fast summary with key points", '["brief"]', '{"slides_count": 5, "minutes": 3}'),
            ("full_deck", "Full Presentation", "Complete slide deck with charts", '["brief", "slides", "chart"]', '{"slides_count": 12, "minutes": 5}'),
            ("media_bundle", "Media Package", "Brief, slides, and podcast", '["brief", "slides", "podcast"]', '{"slides_count": 8, "minutes": 8}'),
            ("complete_bundle", "Everything Bundle", "All outputs in one package", '["brief", "slides", "sheet", "chart", "podcast", "zip"]', '{"slides_count": 10, "minutes": 10}'),
            ("research_pack", "Research Pack", "Brief with detailed analysis", '["brief", "chart"]', '{"slides_count": 6, "minutes": 4}')
        ]
        
        for preset_id, name, desc, outputs, settings in default_presets:
            c.execute("""INSERT OR IGNORE INTO presets(id, name, description, outputs, settings_json, created_at) 
                         VALUES(?, ?, ?, ?, ?, ?)""",
                     (preset_id, name, desc, outputs, settings, int(time.time())))

# Initialize on import
init_db()

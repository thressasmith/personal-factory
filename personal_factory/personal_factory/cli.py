#!/usr/bin/env python3
"""
Personal Factory CLI Helper

Commands:
python cli.py files path1 path2 ... → calls /ingest_files
python cli.py urls url1 url2 ... → calls /ingest_batch
python cli.py ask "query" → calls /ask
python cli.py web-ask "query" → calls /web_ask
python cli.py compose --topic "X" --outs brief,slides,chart,zip → calls /compose
python cli.py nightly → calls /ops/nightly
python cli.py artifacts → list all artifacts with title + type + path
"""

import sys
import argparse
import requests
import json
from pathlib import Path
from datetime import datetime

API_BASE = "http://127.0.0.1:8000"

def upload_files(file_paths):
    """Upload multiple files to /ingest_files"""
    files = []
    for path in file_paths:
        file_path = Path(path)
        if not file_path.exists():
            print(f"Error: File not found: {path}")
            continue
        files.append(('files', (file_path.name, open(file_path, 'rb'))))
    
    if not files:
        print("No valid files to upload")
        return
    
    try:
        response = requests.post(f"{API_BASE}/ingest_files", files=files)
        response.raise_for_status()
        result = response.json()
        
        print(f"✅ Uploaded {result['successful_files']}/{result['total_files']} files")
        print(f"📄 Total chunks: {result['total_chunks']}")
        
        for file_result in result['results']:
            if file_result['status'] == 'success':
                print(f"  ✓ {file_result['filename']}: {file_result['chunks']} chunks")
            else:
                print(f"  ✗ {file_result['filename']}: {file_result['error']}")
    
    except requests.exceptions.RequestException as e:
        print(f"Error uploading files: {e}")
    finally:
        # Close file handles
        for _, (_, file_handle) in files:
            file_handle.close()

def ingest_urls(urls):
    """Ingest URLs via /ingest_batch"""
    items = [{"type": "url", "value": url} for url in urls]
    
    try:
        response = requests.post(f"{API_BASE}/ingest_batch", json={"items": items})
        response.raise_for_status()
        result = response.json()
        
        print(f"✅ Processed {result['successful_items']}/{result['total_items']} URLs")
        print(f"📄 Total chunks: {result['total_chunks']}")
        
        for item_result in result['results']:
            if item_result['status'] == 'success':
                print(f"  ✓ {item_result['item']['value']}: {item_result['chunks']} chunks")
            else:
                print(f"  ✗ {item_result['item']['value']}: {item_result['error']}")
    
    except requests.exceptions.RequestException as e:
        print(f"Error processing URLs: {e}")

def ask_question(query):
    """Ask a question via /ask"""
    try:
        response = requests.post(f"{API_BASE}/ask", json={"query": query})
        response.raise_for_status()
        result = response.json()
        
        answer = result['answer']
        print(f"\n✨ Summary:\n{answer['summary']}\n")
        
        if answer['key_steps']:
            print("✅ Key Steps:")
            for i, step in enumerate(answer['key_steps'], 1):
                print(f"  {i}. {step}")
        
        if answer['citations']:
            print(f"\n📚 Citations:")
            for citation in answer['citations']:
                print(f"  - {citation}")
    
    except requests.exceptions.RequestException as e:
        print(f"Error asking question: {e}")

def web_ask(query):
    """Ask a web question via /web_ask"""
    try:
        response = requests.post(f"{API_BASE}/web_ask", json={
            "query": query,
            "k": 6,
            "max_results": 10,
            "max_pages": 5
        })
        response.raise_for_status()
        result = response.json()
        
        answer = result['answer']
        print(f"\n✨ Summary:\n{answer['summary']}\n")
        
        if answer['key_steps']:
            print("✅ Key Steps:")
            for i, step in enumerate(answer['key_steps'], 1):
                print(f"  {i}. {step}")
        
        if answer['citations']:
            print(f"\n📚 Citations:")
            for citation in answer['citations']:
                print(f"  - {citation}")
        
        if result.get('sources'):
            print(f"\n🌐 Web Sources:")
            for source in result['sources'][:3]:
                print(f"  - {source['title']}: {source['url']}")
    
    except requests.exceptions.RequestException as e:
        print(f"Error with web search: {e}")

def compose(topic=None, scripture=None, outputs=None, **kwargs):
    """Compose outputs via /compose"""
    inputs = {}
    if topic:
        inputs['topic'] = topic
    if scripture:
        inputs['scripture'] = scripture
    
    # Parse additional kwargs
    for key, value in kwargs.items():
        if key in ['notes', 'minutes', 'slides_count', 'chart_kind', 'use_web']:
            inputs[key] = value
    
    if not outputs:
        outputs = ['brief']
    elif isinstance(outputs, str):
        outputs = [o.strip() for o in outputs.split(',')]
    
    try:
        response = requests.post(f"{API_BASE}/compose", json={
            "inputs": inputs,
            "outputs": outputs
        })
        response.raise_for_status()
        result = response.json()
        
        print(f"✅ Composed {result['created']} artifacts for: {result['topic']}")
        
        for artifact in result['artifacts']:
            if 'error' in artifact:
                print(f"  ✗ {artifact['type']}: {artifact['error']}")
            else:
                print(f"  ✓ {artifact['type']}: {artifact['path']}")
        
        if result.get('zip_path'):
            print(f"\n📦 Bundle: {result['zip_path']}")
    
    except requests.exceptions.RequestException as e:
        print(f"Error composing: {e}")

def run_nightly():
    """Run nightly housekeeping tasks"""
    try:
        from ops.nightly import run_nightly_tasks
        
        print("🌙 Starting nightly housekeeping tasks...")
        results = run_nightly_tasks()
        
        print(f"\n✅ Nightly tasks completed!")
        print(f"⏱️  Duration: {results['duration_seconds']:.1f} seconds")
        print(f"📊 Success rate: {results['success_rate']:.1%}")
        
        if results['errors']:
            print(f"\n⚠️  Errors encountered:")
            for error in results['errors']:
                print(f"  - {error}")
        
        print(f"\n📄 Detailed logs: out/logs/{datetime.now().strftime('%Y-%m-%d')}.log")
        print(f"📈 Metrics: out/evals/{datetime.now().strftime('%Y-%m-%d')}.json")
    
    except ImportError as e:
        print(f"Error: Could not import nightly tasks: {e}")
    except Exception as e:
        print(f"Error running nightly tasks: {e}")

def list_artifacts():
    """List all artifacts"""
    try:
        response = requests.get(f"{API_BASE}/artifacts")
        response.raise_for_status()
        artifacts = response.json()
        
        if not artifacts:
            print("No artifacts found")
            return
        
        print(f"\n📦 Found {len(artifacts)} artifacts:\n")
        
        for artifact in artifacts:
            title = artifact.get('title', 'Untitled')
            artifact_type = artifact.get('type', 'unknown')
            path = artifact.get('path', 'N/A')
            created = artifact.get('created_at', 'Unknown')
            
            print(f"📄 {title}")
            print(f"   Type: {artifact_type}")
            print(f"   Path: {path}")
            print(f"   Created: {created}")
            print()
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching artifacts: {e}")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1]
    
    if command == "files":
        if len(sys.argv) < 3:
            print("Usage: python cli.py files path1 path2 ...")
            return
        file_paths = sys.argv[2:]
        upload_files(file_paths)
    
    elif command == "urls":
        if len(sys.argv) < 3:
            print("Usage: python cli.py urls url1 url2 ...")
            return
        urls = sys.argv[2:]
        ingest_urls(urls)
    
    elif command == "ask":
        if len(sys.argv) < 3:
            print("Usage: python cli.py ask \"your question\"")
            return
        query = " ".join(sys.argv[2:])
        ask_question(query)
    
    elif command == "web-ask":
        if len(sys.argv) < 3:
            print("Usage: python cli.py web-ask \"your question\"")
            return
        query = " ".join(sys.argv[2:])
        web_ask(query)
    
    elif command == "compose":
        parser = argparse.ArgumentParser(prog="python cli.py compose")
        parser.add_argument("--topic", help="Topic to research")
        parser.add_argument("--scripture", help="Scripture reference")
        parser.add_argument("--outs", help="Comma-separated outputs: brief,slides,sheet,chart,podcast,zip")
        parser.add_argument("--notes", help="Additional notes")
        parser.add_argument("--minutes", type=int, default=8, help="Podcast minutes")
        parser.add_argument("--slides-count", type=int, default=10, help="Number of slides")
        parser.add_argument("--chart-kind", default="bar", help="Chart type")
        parser.add_argument("--use-web", action="store_true", help="Use web search")
        
        args = parser.parse_args(sys.argv[2:])
        
        if not args.topic and not args.scripture:
            print("Error: Must provide --topic or --scripture")
            return
        
        compose(
            topic=args.topic,
            scripture=args.scripture,
            outputs=args.outs,
            notes=args.notes,
            minutes=args.minutes,
            slides_count=args.slides_count,
            chart_kind=args.chart_kind,
            use_web=args.use_web
        )
    
    elif command == "nightly":
        run_nightly()
    
    elif command == "artifacts":
        list_artifacts()
    
    else:
        print(f"Unknown command: {command}")
        print(__doc__)

if __name__ == "__main__":
    main()

"""
Operations and scheduling for Personal Factory
"""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
import json

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    SCHEDULER_AVAILABLE = True
except ImportError:
    SCHEDULER_AVAILABLE = False

from ingest.loaders import load_pdf, load_text, smart_chunk
from rag.store import upsert
from rag.retriever import retrieve

def check_for_new_data():
    """Check data/ directory for new files to ingest"""
    data_dir = Path("data")
    if not data_dir.exists():
        data_dir.mkdir(exist_ok=True)
        return
    
    processed_files_path = Path("out/processed_files.json")
    
    # Load list of already processed files
    processed_files = set()
    if processed_files_path.exists():
        try:
            with open(processed_files_path, 'r') as f:
                processed_files = set(json.load(f))
        except Exception:
            processed_files = set()
    
    # Find new files
    new_files = []
    for file_path in data_dir.rglob('*'):
        if file_path.is_file() and str(file_path) not in processed_files:
            new_files.append(file_path)
    
    print(f"Found {len(new_files)} new files to process")
    
    # Process new files
    newly_processed = []
    for file_path in new_files:
        try:
            if file_path.suffix.lower() == '.pdf':
                text = load_pdf(str(file_path))
            elif file_path.suffix.lower() in ['.txt', '.md']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = load_text(f.read())
            else:
                print(f"Skipping unsupported file type: {file_path}")
                continue
            
            # Chunk and ingest
            chunks = smart_chunk(text)
            if chunks:
                chunk_texts = [chunk["text"] for chunk in chunks]
                metadata = []
                for i, chunk in enumerate(chunks):
                    meta = {
                        "source": f"Auto-ingested: {file_path.name}",
                        "chunk_index": i,
                        "file_path": str(file_path),
                        "ingested_at": datetime.now().isoformat()
                    }
                    metadata.append(meta)
                
                upsert(chunk_texts, metadata)
                newly_processed.append(str(file_path))
                print(f"Processed: {file_path.name} ({len(chunks)} chunks)")
        
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
    
    # Update processed files list
    if newly_processed:
        all_processed = list(processed_files) + newly_processed
        os.makedirs("out", exist_ok=True)
        with open(processed_files_path, 'w') as f:
            json.dump(all_processed, f)
        
        print(f"Auto-ingested {len(newly_processed)} new files")

def run_simple_eval():
    """Run a simple evaluation of the RAG system"""
    
    # Simple test questions
    test_questions = [
        "What is the main topic discussed?",
        "What are the key findings?", 
        "What recommendations are made?",
        "What data is presented?",
        "What are the conclusions?",
        "What methodology was used?",
        "What are the limitations?",
        "What future work is suggested?",
        "What are the implications?",
        "How does this relate to other research?"
    ]
    
    results = []
    
    for question in test_questions:
        try:
            # Retrieve sources
            sources = retrieve(question, k=5)
            
            # Simple evaluation metrics
            result = {
                "question": question,
                "sources_found": len(sources),
                "avg_score": sum(s.get('score', 0) for s in sources) / len(sources) if sources else 0,
                "has_results": len(sources) > 0,
                "timestamp": datetime.now().isoformat()
            }
            
            results.append(result)
        
        except Exception as e:
            results.append({
                "question": question,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
    
    # Calculate summary metrics
    successful_queries = [r for r in results if "error" not in r and r["has_results"]]
    
    summary = {
        "total_questions": len(test_questions),
        "successful_queries": len(successful_queries),
        "success_rate": len(successful_queries) / len(test_questions) if test_questions else 0,
        "avg_sources_per_query": sum(r["sources_found"] for r in successful_queries) / len(successful_queries) if successful_queries else 0,
        "avg_relevance_score": sum(r["avg_score"] for r in successful_queries) / len(successful_queries) if successful_queries else 0,
        "evaluation_time": datetime.now().isoformat()
    }
    
    # Save results
    os.makedirs("out/evals", exist_ok=True)
    eval_data = {
        "summary": summary,
        "detailed_results": results
    }
    
    with open("out/evals/latest.json", 'w') as f:
        json.dump(eval_data, f, indent=2)
    
    # Create simple HTML report
    create_eval_html_report(eval_data)
    
    print(f"Evaluation completed: {summary['success_rate']:.1%} success rate")

def create_eval_html_report(eval_data: Dict[str, Any]):
    """Create a simple HTML report for evaluation results"""
    
    summary = eval_data["summary"]
    results = eval_data["detailed_results"]
    
    html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Personal Factory Evaluation Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .summary {{ background: #f5f5f5; padding: 15px; border-radius: 5px; }}
        .success {{ color: green; }}
        .error {{ color: red; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <h1>Personal Factory Evaluation Report</h1>
    
    <div class="summary">
        <h2>Summary</h2>
        <p><strong>Success Rate:</strong> {summary['success_rate']:.1%}</p>
        <p><strong>Successful Queries:</strong> {summary['successful_queries']}/{summary['total_questions']}</p>
        <p><strong>Average Sources per Query:</strong> {summary['avg_sources_per_query']:.1f}</p>
        <p><strong>Average Relevance Score:</strong> {summary['avg_relevance_score']:.3f}</p>
        <p><strong>Evaluation Time:</strong> {summary['evaluation_time']}</p>
    </div>
    
    <h2>Detailed Results</h2>
    <table>
        <tr>
            <th>Question</th>
            <th>Sources Found</th>
            <th>Avg Score</th>
            <th>Status</th>
        </tr>
"""
    
    for result in results:
        if "error" in result:
            status = f'<span class="error">Error: {result["error"]}</span>'
            sources = "N/A"
            score = "N/A"
        else:
            status = '<span class="success">Success</span>' if result["has_results"] else "No results"
            sources = str(result["sources_found"])
            score = f"{result['avg_score']:.3f}"
        
        html_content += f"""
        <tr>
            <td>{result['question']}</td>
            <td>{sources}</td>
            <td>{score}</td>
            <td>{status}</td>
        </tr>
"""
    
    html_content += """
    </table>
    
    <p><em>Generated by Personal Factory automated evaluation</em></p>
</body>
</html>
"""
    
    with open("out/evals/latest.html", 'w') as f:
        f.write(html_content)

def nightly_job():
    """Main nightly job that runs all maintenance tasks"""
    print(f"Starting nightly job at {datetime.now()}")
    
    try:
        # Check for new data
        check_for_new_data()
        
        # Run evaluation
        run_simple_eval()
        
        print("Nightly job completed successfully")
    
    except Exception as e:
        print(f"Nightly job failed: {e}")

def start_scheduler():
    """Start the background scheduler"""
    if not SCHEDULER_AVAILABLE:
        print("APScheduler not available. Install with: pip install apscheduler")
        return None
    
    scheduler = BackgroundScheduler()
    
    # Schedule nightly job at 2 AM
    scheduler.add_job(
        nightly_job,
        CronTrigger(hour=2, minute=0),
        id='nightly_maintenance',
        name='Nightly Maintenance Job'
    )
    
    scheduler.start()
    print("Scheduler started. Nightly job will run at 2:00 AM daily.")
    
    return scheduler

def run_manual_maintenance():
    """Run maintenance tasks manually"""
    print("Running manual maintenance...")
    nightly_job()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "manual":
        # Run maintenance manually
        run_manual_maintenance()
    else:
        # Start scheduler and keep running
        scheduler = start_scheduler()
        
        if scheduler:
            try:
                print("Scheduler running. Press Ctrl+C to stop.")
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("Stopping scheduler...")
                scheduler.shutdown()
        else:
            print("Running manual maintenance instead...")
            run_manual_maintenance()

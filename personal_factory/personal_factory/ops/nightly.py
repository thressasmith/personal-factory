import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List
import os
import asyncio

from ingest.loaders import load_pdf, load_url, load_text, smart_chunk
from rag.store import upsert, get_chroma_client
from rag.retriever import retrieve
from agents.generate import generate_answer
from rag.cache import clear_old_cache, get_cache_stats

def run_nightly_tasks() -> Dict[str, Any]:
    """
    Run nightly housekeeping tasks
    
    Returns:
        Dictionary with task results and metrics
    """
    start_time = datetime.now()
    
    # Create logs directory
    logs_dir = Path("out/logs")
    evals_dir = Path("out/evals")
    logs_dir.mkdir(parents=True, exist_ok=True)
    evals_dir.mkdir(parents=True, exist_ok=True)
    
    date_str = start_time.strftime("%Y-%m-%d")
    log_file = logs_dir / f"{date_str}.log"
    metrics_file = evals_dir / f"{date_str}.json"
    
    results = {
        "start_time": start_time.isoformat(),
        "tasks": {},
        "errors": []
    }
    
    def log_message(message: str):
        """Log message to both console and file"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}"
        print(log_line)
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_line + "\n")
    
    log_message("Starting nightly housekeeping tasks")
    
    # Task 1: Re-index data directory
    try:
        log_message("Task 1: Re-indexing /data directory")
        reindex_result = reindex_data_directory()
        results["tasks"]["reindex_data"] = reindex_result
        log_message(f"Re-indexing completed: {reindex_result['files_processed']} files, {reindex_result['chunks_added']} chunks")
    except Exception as e:
        error_msg = f"Re-indexing failed: {str(e)}"
        log_message(error_msg)
        results["errors"].append(error_msg)
        results["tasks"]["reindex_data"] = {"status": "failed", "error": str(e)}
    
    # Task 2: Refresh persisted URLs (sample refresh)
    try:
        log_message("Task 2: Refreshing persisted URLs")
        refresh_result = refresh_persisted_urls()
        results["tasks"]["refresh_urls"] = refresh_result
        log_message(f"URL refresh completed: {refresh_result['refreshed']} URLs updated")
    except Exception as e:
        error_msg = f"URL refresh failed: {str(e)}"
        log_message(error_msg)
        results["errors"].append(error_msg)
        results["tasks"]["refresh_urls"] = {"status": "failed", "error": str(e)}
    
    # Task 3: Run random RAGAS evaluations
    try:
        log_message("Task 3: Running random RAGAS evaluations")
        eval_result = run_random_evaluations(num_evals=10)
        results["tasks"]["ragas_evals"] = eval_result
        log_message(f"Evaluations completed: avg score {eval_result['average_score']:.3f}")
    except Exception as e:
        error_msg = f"Evaluations failed: {str(e)}"
        log_message(error_msg)
        results["errors"].append(error_msg)
        results["tasks"]["ragas_evals"] = {"status": "failed", "error": str(e)}
    
    # Task 4: Clean up old cache
    try:
        log_message("Task 4: Cleaning up old cache entries")
        cache_result = cleanup_old_cache()
        results["tasks"]["cache_cleanup"] = cache_result
        log_message(f"Cache cleanup completed: {cache_result['entries_removed']} entries removed")
    except Exception as e:
        error_msg = f"Cache cleanup failed: {str(e)}"
        log_message(error_msg)
        results["errors"].append(error_msg)
        results["tasks"]["cache_cleanup"] = {"status": "failed", "error": str(e)}
    
    # Task 5: System health check
    try:
        log_message("Task 5: Running system health check")
        health_result = system_health_check()
        results["tasks"]["health_check"] = health_result
        log_message(f"Health check completed: {health_result['status']}")
    except Exception as e:
        error_msg = f"Health check failed: {str(e)}"
        log_message(error_msg)
        results["errors"].append(error_msg)
        results["tasks"]["health_check"] = {"status": "failed", "error": str(e)}
    
    # Finalize results
    end_time = datetime.now()
    results["end_time"] = end_time.isoformat()
    results["duration_seconds"] = (end_time - start_time).total_seconds()
    results["success_rate"] = len([t for t in results["tasks"].values() if t.get("status") != "failed"]) / len(results["tasks"])
    
    # Save metrics to JSON
    with open(metrics_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    log_message(f"Nightly tasks completed in {results['duration_seconds']:.1f}s")
    log_message(f"Success rate: {results['success_rate']:.1%}")
    log_message(f"Metrics saved to: {metrics_file}")
    
    return results

def reindex_data_directory() -> Dict[str, Any]:
    """Re-index files in the data directory"""
    data_dir = Path("data")
    
    if not data_dir.exists():
        return {"status": "skipped", "reason": "data directory not found", "files_processed": 0, "chunks_added": 0}
    
    files_processed = 0
    chunks_added = 0
    
    # Find files to process
    file_patterns = ["*.pdf", "*.txt", "*.md"]
    files_to_process = []
    
    for pattern in file_patterns:
        files_to_process.extend(data_dir.glob(pattern))
    
    for file_path in files_to_process:
        try:
            # Load file content
            if file_path.suffix.lower() == '.pdf':
                text = load_pdf(str(file_path))
            else:
                text = load_text(file_path.read_text(encoding='utf-8'))
            
            if text.strip():
                # Chunk and upsert
                chunks = smart_chunk(text)
                chunk_texts = [chunk["text"] for chunk in chunks]
                
                metadata = []
                for i, chunk in enumerate(chunks):
                    meta = {
                        "source": str(file_path),
                        "chunk_index": i,
                        "file_type": "data_directory",
                        "reindexed_at": datetime.now().isoformat()
                    }
                    metadata.append(meta)
                
                upsert(chunk_texts, metadata)
                files_processed += 1
                chunks_added += len(chunks)
        
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
    
    return {
        "status": "completed",
        "files_processed": files_processed,
        "chunks_added": chunks_added,
        "files_found": len(files_to_process)
    }

def refresh_persisted_urls() -> Dict[str, Any]:
    """Refresh a sample of persisted URLs to check for updates"""
    # This would ideally check web documents stored in the database
    # For now, simulate the process
    
    # In a real implementation, you would:
    # 1. Query web_docs table for URLs to refresh
    # 2. Re-fetch content from URLs
    # 3. Compare with stored content
    # 4. Update if changed
    
    return {
        "status": "completed",
        "refreshed": 0,
        "checked": 0,
        "updated": 0,
        "note": "URL refresh functionality requires web document tracking"
    }

def run_random_evaluations(num_evals: int = 10) -> Dict[str, Any]:
    """Run random RAGAS-style evaluations on the knowledge base"""
    
    # Sample evaluation questions
    eval_questions = [
        "What is personal productivity?",
        "How does artificial intelligence work?",
        "What are the benefits of knowledge management?",
        "How can I improve my research workflow?",
        "What is retrieval-augmented generation?",
        "How do I organize information effectively?",
        "What are the key principles of automation?",
        "How can technology enhance learning?",
        "What is the future of work?",
        "How do I build better habits?"
    ]
    
    evaluations = []
    scores = []
    
    for i in range(min(num_evals, len(eval_questions))):
        question = random.choice(eval_questions)
        
        try:
            # Retrieve relevant documents
            sources = retrieve(question, k=5)
            
            # Generate answer
            answer = generate_answer(question, sources)
            
            # Simple evaluation metrics
            relevance_score = evaluate_relevance(question, answer, sources)
            completeness_score = evaluate_completeness(answer)
            coherence_score = evaluate_coherence(answer)
            
            overall_score = (relevance_score + completeness_score + coherence_score) / 3
            
            evaluation = {
                "question": question,
                "answer_summary": answer.summary[:200] + "..." if len(answer.summary) > 200 else answer.summary,
                "sources_count": len(sources),
                "relevance_score": relevance_score,
                "completeness_score": completeness_score,
                "coherence_score": coherence_score,
                "overall_score": overall_score
            }
            
            evaluations.append(evaluation)
            scores.append(overall_score)
        
        except Exception as e:
            print(f"Evaluation failed for question '{question}': {e}")
    
    average_score = sum(scores) / len(scores) if scores else 0
    
    return {
        "status": "completed",
        "evaluations_run": len(evaluations),
        "average_score": average_score,
        "evaluations": evaluations
    }

def evaluate_relevance(question: str, answer, sources: List[Dict]) -> float:
    """Evaluate if the answer is relevant to the question"""
    # Simple heuristic: check if key words from question appear in answer
    question_words = set(question.lower().split())
    answer_words = set(answer.summary.lower().split())
    
    overlap = len(question_words & answer_words)
    relevance = min(1.0, overlap / max(len(question_words), 1))
    
    # Bonus if sources were found
    if sources:
        relevance = min(1.0, relevance + 0.2)
    
    return relevance

def evaluate_completeness(answer) -> float:
    """Evaluate if the answer is complete"""
    # Simple heuristic based on answer length and structure
    summary_length = len(answer.summary)
    has_steps = len(answer.key_steps) > 0
    has_citations = len(answer.citations) > 0
    
    completeness = 0.0
    
    # Length component
    if summary_length > 100:
        completeness += 0.4
    elif summary_length > 50:
        completeness += 0.2
    
    # Structure components
    if has_steps:
        completeness += 0.3
    if has_citations:
        completeness += 0.3
    
    return min(1.0, completeness)

def evaluate_coherence(answer) -> float:
    """Evaluate if the answer is coherent"""
    # Simple heuristic: check for common coherence indicators
    summary = answer.summary.lower()
    
    coherence = 0.5  # Base score
    
    # Positive indicators
    if any(word in summary for word in ["therefore", "however", "furthermore", "additionally"]):
        coherence += 0.2
    
    if len(answer.key_steps) > 1:
        coherence += 0.1
    
    # Negative indicators
    if "i don't know" in summary or "no information" in summary:
        coherence -= 0.3
    
    return max(0.0, min(1.0, coherence))

def cleanup_old_cache() -> Dict[str, Any]:
    """Clean up old cache entries"""
    try:
        # Clear cache entries older than 7 days
        entries_removed = clear_old_cache(days=7)
        cache_stats = get_cache_stats()
        
        return {
            "status": "completed",
            "entries_removed": entries_removed,
            "remaining_entries": cache_stats["total_entries"],
            "cache_size_bytes": cache_stats["cache_file_size"]
        }
    except Exception as e:
        return {
            "status": "failed",
            "error": str(e),
            "entries_removed": 0
        }

def system_health_check() -> Dict[str, Any]:
    """Perform basic system health checks"""
    health = {
        "status": "healthy",
        "checks": {}
    }
    
    # Check disk space
    try:
        import shutil
        total, used, free = shutil.disk_usage(".")
        free_gb = free / (1024**3)
        health["checks"]["disk_space"] = {
            "free_gb": round(free_gb, 2),
            "status": "ok" if free_gb > 1 else "warning"
        }
        if free_gb <= 1:
            health["status"] = "warning"
    except Exception as e:
        health["checks"]["disk_space"] = {"status": "error", "error": str(e)}
        health["status"] = "error"
    
    # Check ChromaDB
    try:
        client = get_chroma_client()
        collections = client.list_collections()
        health["checks"]["chromadb"] = {
            "status": "ok",
            "collections_count": len(collections)
        }
    except Exception as e:
        health["checks"]["chromadb"] = {"status": "error", "error": str(e)}
        health["status"] = "error"
    
    # Check cache
    try:
        cache_stats = get_cache_stats()
        health["checks"]["cache"] = {
            "status": "ok",
            "total_entries": cache_stats["total_entries"],
            "avg_access_count": cache_stats["avg_access_count"]
        }
    except Exception as e:
        health["checks"]["cache"] = {"status": "error", "error": str(e)}
        health["status"] = "error"
    
    return health

if __name__ == "__main__":
    # Allow running nightly tasks directly
    results = run_nightly_tasks()
    print(f"Nightly tasks completed with {results['success_rate']:.1%} success rate")

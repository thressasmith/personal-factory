from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import json
import asyncio
from datetime import datetime
import os
from pathlib import Path
import uuid
import tempfile
import zipfile
import io

from ingest.loaders import load_pdf, load_url, load_text, smart_chunk
from rag.store import upsert, query as rag_query, get_chroma_client
from rag.retriever import retrieve, retrieve_from_collection
from rag.embeddings import embed_texts
from agents.generate import generate_answer
from agents.uitars import run_research_pack, run_devotional_pack, run_transcript_pack, run_strategy_pack
from artifacts.artifacts import list_artifacts, get_artifact, action as artifact_action
from web.search import search_ddg, gather_pages, filter_urls
from exports.slides import make_slides
from exports.sheets import make_pricing_sheet
from exports.charts import make_chart
from exports.podcast import make_podcast
from exports.pdfs import make_pdf
from exports.images import generate_image
from exports.music import generate_music
from config.settings import get_settings, BUDGET_MAX_TOKENS, MAX_TOOL_TIME_S
from agents.tools import register, Tool, run_tool
from agents.planner import cheap_plan_from_query, Plan
from agents.omni import execute_tool_plan
from app.services.compose_service import run_compose
from app.models import db
from app.share import create_share, load_share
from app.observability import logger
from app.checkpoint import checkpoint_manager
from app.watchdog import watchdog, start_watchdog_monitor
from app.routes import dictate as dictate_routes
from app.routes import chat as chat_routes
from app.retention import retention_manager
from app.citations import citations_service
from integrations.auto_push import auto_push_orchestrator
from app.embed import get_artifact_embed_html, get_artifact_embed_code
import re, time, uuid, json, shutil

app = FastAPI(title="Personal Factory API", version="1.0.0")

# CORS for localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:*", "http://127.0.0.1:*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for artifact downloads
from pathlib import Path
out_dir = Path("out")
out_dir.mkdir(exist_ok=True)
app.mount("/files", StaticFiles(directory=str(out_dir)), name="files")

@app.on_event("startup")
async def startup_event():
    """Initialize watchdog monitoring on startup"""
    start_watchdog_monitor()
    logger.info("app", "Personal Factory API started with watchdog monitoring")

# Include dictation router
app.include_router(dictate_routes.router)
app.include_router(chat_routes.router)

# Suggestion constants
COMMON_INTENTS = [
    "make a 10-slide deck on ",
    "create a podcast about ",
    "research and brief on ",
    "summarize these links: ",
    "compare A vs B with citations",
]

# Tool registrations (wire to existing functions)
def _tool_web_enrich(query: str):
    from agents.web_enrich import build_web_context_multi
    return build_web_context_multi(query)

def _tool_ask(query: str):
    from rag.retriever import retrieve
    from agents.generate import generate_answer
    ctx = retrieve(query, k=8)
    ans = generate_answer(query, ctx or [])
    return {"answer": ans.model_dump(), "ctx": ctx}

def _tool_compose(topic: str, outputs: list | None = None, slides_count: int | None = None, minutes: int | None = None):
    return run_compose(
        topic=topic, 
        outputs=outputs or ["brief","slides","podcast","zip"], 
        slides_count=slides_count or 10, 
        minutes=minutes or 8
    )

register(Tool(
    name="web_enrich", 
    schema={"query":{"type":"string"}}, 
    call=_tool_web_enrich, 
    timeout_s=MAX_TOOL_TIME_S
))
register(Tool(
    name="ask", 
    schema={"query":{"type":"string"}}, 
    call=_tool_ask, 
    timeout_s=MAX_TOOL_TIME_S
))
register(Tool(
    name="compose",
    schema={
        "topic":{"type":"string"},
        "outputs":{"type":"array","items":{"type":"string"}},
        "slides_count":{"type":"number"},
        "minutes":{"type":"number"}
    },
    call=_tool_compose,
    timeout_s=MAX_TOOL_TIME_S
))

# Pydantic models
class IngestRequest(BaseModel):
    type: str  # "pdf" | "url" | "text"
    value: str
    title: Optional[str] = None

class AskRequest(BaseModel):
    query: str
    k: Optional[int] = 6

class AssetBrief(BaseModel):
    slides: Optional[Dict[str, Any]] = None
    sheet: Optional[Dict[str, Any]] = None
    chart: Optional[Dict[str, Any]] = None
    podcast: Optional[Dict[str, Any]] = None

class RunPackRequest(BaseModel):
    pack: str  # "ResearchPack" | "DevotionalPack" | "TranscriptPack"
    params: Dict[str, Any]

class WebAskRequest(BaseModel):
    query: str
    k: int = 6
    max_results: int = 10
    max_pages: int = 6
    allow_domains: Optional[List[str]] = None
    block_domains: Optional[List[str]] = None
    persist: bool = False  # if true, save into main KB

class WebFindRequest(BaseModel):
    query: str
    max_results: int = 10
    allow_domains: Optional[List[str]] = None
    block_domains: Optional[List[str]] = None

class WebIngestRequest(BaseModel):
    urls: List[str]
    max_pages: int = 8
    collection: str = "personal_factory_docs"

class RSSRequest(BaseModel):
    feed_url: str
    limit: int = 10

class YouTubeRequest(BaseModel):
    urls: List[str]

class SitemapRequest(BaseModel):
    sitemap_url: str
    max_pages: int = 50

class IngestBatchItem(BaseModel):
    type: str  # "url" | "text"
    value: str
    title: Optional[str] = None

class IngestBatchRequest(BaseModel):
    items: List[IngestBatchItem]

class ComposeInputs(BaseModel):
    topic: Optional[str] = None
    scripture: Optional[str] = None
    notes: Optional[str] = None
    minutes: Optional[int] = 8
    slides_count: Optional[int] = 10
    chart_kind: Optional[str] = "bar"
    pricing_tiers: Optional[List[Dict[str, Any]]] = None
    use_web: Optional[bool] = False

class ComposeRequest(BaseModel):
    inputs: ComposeInputs
    outputs: List[str]  # any of: "brief","slides","sheet","chart","podcast","zip"

class PlanIn(BaseModel):
    query: str
    budget_tokens: int | None = None

class OmniIn(BaseModel):
    query: str

class SuggestIn(BaseModel):
    q: str

# Global event queue for SSE
event_queue = asyncio.Queue()

@app.post("/suggest")
def suggest(body: SuggestIn):
    """Generate query suggestions based on heuristics"""
    q = (body.q or "").strip()
    # lightweight heuristic suggestions; no LLM required
    seeds = []
    if not q:
        seeds = COMMON_INTENTS[:5]
    else:
        base = re.sub(r"\s+", " ", q)
        seeds = [
            f"make a podcast about {base}",
            f"make slides + chart on {base}",
            f"research {base} and generate a brief",
            f"ingest and summarize: {base}",
            f"compose bundle on {base} (brief, slides, podcast, zip)"
        ]
    return {"suggestions": seeds[:5], "ts": int(time.time())}

@app.get("/health")
async def health():
    return {"ok": True}

@app.post("/ingest")
async def ingest(request: IngestRequest):
    try:
        # Extract text based on type
        if request.type == "pdf":
            text = load_pdf(request.value)
        elif request.type == "url":
            text = load_url(request.value)
        elif request.type == "text":
            text = load_text(request.value)
        else:
            raise HTTPException(status_code=400, detail="Invalid type. Must be 'pdf', 'url', or 'text'")
        
        # Smart chunk the text
        chunks = smart_chunk(text)
        
        # Prepare metadata
        metadata = []
        for i, chunk in enumerate(chunks):
            meta = {
                "source": request.title or request.value[:100],
                "chunk_index": i,
                "section_idx": chunk.get("section_idx", 0),
                "start": chunk.get("start", 0),
                "end": chunk.get("end", len(chunk["text"]))
            }
            metadata.append(meta)
        
        # Extract just the text for embedding
        chunk_texts = [chunk["text"] for chunk in chunks]
        
        # Upsert to vector store
        upsert(chunk_texts, metadata)
        
        # Calculate approximate token count
        tokens = sum(len(text.split()) for text in chunk_texts) * 1.3  # rough estimate
        
        return {
            "chunks": len(chunks),
            "tokens": int(tokens),
            "source": request.title or request.value[:100]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask")
async def ask(request: AskRequest):
    try:
        # Retrieve relevant documents
        sources = retrieve(request.query, k=request.k)
        
        if not sources:
            return {
                "answer": {
                    "summary": "I don't have that in my library.",
                    "key_steps": [],
                    "citations": []
                },
                "sources": []
            }
        
        # Generate structured answer
        answer = generate_answer(request.query, sources)
        
        return {
            "answer": answer.model_dump(),
            "sources": sources
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest_audio")
async def ingest_audio(file: UploadFile = File(...)):
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Import faster-whisper for transcription
            from faster_whisper import WhisperModel
            
            # Try medium.en first, fallback to small
            try:
                model = WhisperModel("medium.en")
            except:
                model = WhisperModel("small")
            
            # Transcribe
            segments, info = model.transcribe(tmp_path)
            
            # Combine segments into full text
            transcript_text = " ".join([segment.text for segment in segments])
            
            # Save transcript
            os.makedirs("out/transcripts", exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            transcript_path = f"out/transcripts/{timestamp}.md"
            
            with open(transcript_path, "w") as f:
                f.write(f"# Audio Transcript - {file.filename}\n\n")
                f.write(f"Duration: {info.duration:.1f} seconds\n\n")
                f.write(transcript_text)
            
            # Chunk and embed transcript
            chunks = smart_chunk(transcript_text)
            chunk_texts = [chunk["text"] for chunk in chunks]
            
            # Prepare metadata
            metadata = []
            for i, chunk in enumerate(chunks):
                meta = {
                    "source": f"Audio: {file.filename}",
                    "chunk_index": i,
                    "section_idx": chunk.get("section_idx", 0),
                    "type": "audio_transcript"
                }
                metadata.append(meta)
            
            # Upsert to vector store
            upsert(chunk_texts, metadata)
            
            # Calculate tokens
            tokens = len(transcript_text.split()) * 1.3
            
            return {
                "duration_s": info.duration,
                "tokens": int(tokens),
                "chunks": len(chunks)
            }
        
        finally:
            # Clean up temp file
            os.unlink(tmp_path)
    
    except ImportError:
        raise HTTPException(status_code=500, detail="faster-whisper not available")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/make_assets")
async def make_assets(brief: AssetBrief):
    # This is a simplified version - in a full implementation,
    # this would call individual exporters and register artifacts
    try:
        results = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = f"out/{timestamp}"
        os.makedirs(output_dir, exist_ok=True)
        
        # Placeholder implementation
        if brief.slides:
            # Would call exports.slides.make_slides()
            results.append({"type": "slides", "path": f"{output_dir}/slides.pptx"})
        
        if brief.sheet:
            # Would call exports.sheets.make_pricing_sheet()
            results.append({"type": "sheet", "path": f"{output_dir}/sheet.xlsx"})
        
        if brief.chart:
            # Would call exports.charts.make_chart()
            results.append({"type": "chart", "path": f"{output_dir}/chart.png"})
        
        if brief.podcast:
            # Would call exports.podcast.make_podcast()
            results.append({"type": "podcast", "path": f"{output_dir}/podcast.mp3"})
        
        return {"results": results, "output_dir": output_dir}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/run_pack")
async def run_pack(request: RunPackRequest):
    try:
        if request.pack == "ResearchPack":
            result = await run_research_pack(request.params)
        elif request.pack == "DevotionalPack":
            result = await run_devotional_pack(request.params)
        elif request.pack == "TranscriptPack":
            result = await run_transcript_pack(request.params)
        elif request.pack == "StrategyPack":
            result = await run_strategy_pack(request.params)
        else:
            raise HTTPException(status_code=400, detail="Invalid pack type")
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/artifacts")
async def get_artifacts(pack: Optional[str] = None, type: Optional[str] = None):
    try:
        filters = {}
        if pack:
            filters["pack"] = pack
        if type:
            filters["type"] = type
        
        artifacts = list_artifacts(filters)
        return {"artifacts": artifacts}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/artifacts/{artifact_id}")
async def get_artifact_detail(artifact_id: str):
    try:
        artifact = get_artifact(artifact_id)
        if not artifact:
            raise HTTPException(status_code=404, detail="Artifact not found")
        return artifact
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/artifacts/{artifact_id}/action/{action_name}")
async def artifact_action_endpoint(artifact_id: str, action_name: str):
    try:
        result = artifact_action(artifact_id, action_name)
        return {"result": result}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/web_ask")
async def web_ask(body: WebAskRequest):
    """
    Search the web, extract content, and generate answers with citations
    """
    try:
        # 1) search
        hits = search_ddg(body.query, max_results=body.max_results)
        urls = [h["url"] for h in hits]
        urls = filter_urls(urls, body.allow_domains, body.block_domains)

        # 2) fetch + extract
        pages = await gather_pages(urls, max_pages=body.max_pages)
        if not pages:
            raise HTTPException(status_code=404, detail="No usable pages found")

        # 3) embed + index into a temp collection
        tmp_name = f"webtmp_{uuid.uuid4().hex[:8]}"
        chroma = get_chroma_client()
        tmp = chroma.get_or_create_collection(tmp_name)

        texts = [p["text"] for p in pages]
        embs = embed_texts(texts)
        metadatas = [{"source": p["url"], "title": p.get("title","(untitled)"), "kind": "web"} for p in pages]
        ids = [f"{tmp_name}_{i}" for i in range(len(pages))]
        tmp.add(embeddings=embs, documents=texts, metadatas=metadatas, ids=ids)

        # 4) retrieve from this temp collection only
        ctx = retrieve_from_collection(chroma, tmp_name, body.query, k=body.k)

        # 5) generate structured answer with citations
        answer = generate_answer(body.query, ctx)  # returns {summary, key_steps, citations}

        # 6) optional: persist best docs into main KB
        if body.persist:
            try:
                from rag.store import upsert
                # Get the best chunks to persist
                best_texts = [c["text"] for c in ctx[:body.k]]
                best_metas = []
                for c in ctx[:body.k]:
                    meta = c["metadata"].copy()
                    meta["ingested_via"] = "web_search"
                    meta["query"] = body.query
                    meta["timestamp"] = datetime.now().isoformat()
                    best_metas.append(meta)
                
                if best_texts:
                    upsert(best_texts, best_metas)
            except Exception as e:
                print(f"Warning: Could not persist to main KB: {e}")

        # 7) clean up temp collection (so you don't bloat disk)
        try:
            chroma.delete_collection(tmp_name)
        except Exception as e:
            print(f"Warning: Could not clean up temp collection: {e}")

        # include raw sources for transparency
        sources = [{"title": c["metadata"].get("title", "Unknown"),
                    "url": c["metadata"].get("source", ""),
                    "score": c.get("score", 0.0)}
                   for c in ctx]

        return {
            "answer": answer.model_dump(),
            "sources": sources,
            "searched_urls": urls[:body.max_pages],
            "pages_found": len(pages),
            "query": body.query
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest_files")
async def ingest_files(files: List[UploadFile] = File(...)):
    """
    Ingest multiple files (PDF, TXT, MD) into the knowledge base
    """
    try:
        results = []
        total_chunks = 0
        
        for file in files:
            try:
                # Read file content
                content = await file.read()
                
                # Determine how to process based on file extension
                if file.filename.lower().endswith('.pdf'):
                    text = load_pdf(content)
                elif file.filename.lower().endswith(('.txt', '.md')):
                    text = content.decode('utf-8')
                    text = load_text(text)
                else:
                    # Fallback to text for unknown extensions
                    try:
                        text = content.decode('utf-8')
                        text = load_text(text)
                    except UnicodeDecodeError:
                        results.append({
                            "filename": file.filename,
                            "status": "error",
                            "error": "Could not decode file as text"
                        })
                        continue
                
                # Chunk the text
                chunks = smart_chunk(text)
                chunk_texts = [chunk["text"] for chunk in chunks]
                
                # Prepare metadata
                metadata = []
                for i, chunk in enumerate(chunks):
                    meta = {
                        "source": file.filename,
                        "chunk_index": i,
                        "section_idx": chunk.get("section_idx", 0),
                        "file_type": "uploaded_file",
                        "ingested_at": datetime.now().isoformat()
                    }
                    metadata.append(meta)
                
                # Upsert to vector store
                upsert(chunk_texts, metadata)
                
                results.append({
                    "filename": file.filename,
                    "status": "success",
                    "chunks": len(chunks),
                    "tokens": sum(len(text.split()) for text in chunk_texts)
                })
                total_chunks += len(chunks)
                
            except Exception as e:
                results.append({
                    "filename": file.filename,
                    "status": "error", 
                    "error": str(e)
                })
        
        return {
            "results": results,
            "total_chunks": total_chunks,
            "total_files": len(files),
            "successful_files": len([r for r in results if r["status"] == "success"])
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest_batch")
async def ingest_batch(request: IngestBatchRequest):
    """
    Batch ingest multiple URLs and text items
    """
    try:
        results = []
        total_chunks = 0
        
        for item in request.items:
            try:
                # Extract text based on type
                if item.type == "url":
                    text = load_url(item.value)
                elif item.type == "text":
                    text = load_text(item.value)
                else:
                    results.append({
                        "item": item.model_dump(),
                        "status": "error",
                        "error": f"Unknown type: {item.type}"
                    })
                    continue
                
                # Chunk the text
                chunks = smart_chunk(text)
                chunk_texts = [chunk["text"] for chunk in chunks]
                
                # Prepare metadata
                metadata = []
                for i, chunk in enumerate(chunks):
                    meta = {
                        "source": item.title or item.value[:100],
                        "chunk_index": i,
                        "section_idx": chunk.get("section_idx", 0),
                        "type": item.type,
                        "ingested_at": datetime.now().isoformat()
                    }
                    metadata.append(meta)
                
                # Upsert to vector store
                upsert(chunk_texts, metadata)
                
                results.append({
                    "item": item.dict(),
                    "status": "success",
                    "chunks": len(chunks),
                    "tokens": sum(len(text.split()) for text in chunk_texts)
                })
                total_chunks += len(chunks)
                
            except Exception as e:
                results.append({
                    "item": item.dict(),
                    "status": "error",
                    "error": str(e)
                })
        
        return {
            "results": results,
            "total_chunks": total_chunks,
            "total_items": len(request.items),
            "successful_items": len([r for r in results if r["status"] == "success"])
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/compose")
def compose_endpoint(body: ComposeRequest):
    """
    Compose multiple outputs from inputs (GenSpark-style)
    """
    try:
        topic = body.inputs.topic or "Untitled"
        outs = body.outputs or []
        res = run_compose(
            topic=topic,
            outputs=outs,
            slides_count=body.inputs.slides_count or 10,
            minutes=body.inputs.minutes or 8,
            chart_kind=body.inputs.chart_kind or "bar"
        )
        return res
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"ok": False, "error": str(e)})

# Removed old compose logic - now using shared service

@app.get("/settings")
async def get_app_settings():
    """Get current application settings"""
    return get_settings()

@app.post("/plan")
def make_plan(body: PlanIn):
    """Generate a plan for the given query"""
    plan: Plan = cheap_plan_from_query(body.query or "")
    if body.budget_tokens:
        plan.budget_tokens = min(body.budget_tokens, BUDGET_MAX_TOKENS)
    return plan.model_dump()

@app.post("/omni")
def omni_endpoint(body: OmniIn):
    """Omni endpoint that executes via tool registry"""
    request_id = uuid.uuid4().hex[:8]
    logger.set_request_id(request_id)
    
    start_time = time.time()
    logger.info("omni", f"Starting omni execution: {body.query}")
    
    try:
        with logger.time_operation("omni", "execute_plan"):
            res = execute_tool_plan(body.query or "")
        
        # Save run to history with auto-generated tags
        pid = "default"  # or derive from UI selector later
        rid = uuid.uuid4().hex
        plan_data = res.get("plan", {})
        
        # Auto-generate tags based on content
        auto_tags = []
        query_lower = body.query.lower()
        if "slide" in query_lower or "presentation" in query_lower:
            auto_tags.append("slides")
        if "podcast" in query_lower or "audio" in query_lower:
            auto_tags.append("podcast")
        if "chart" in query_lower or "graph" in query_lower:
            auto_tags.append("chart")
        if "brief" in query_lower or "summary" in query_lower:
            auto_tags.append("brief")
        if "research" in query_lower:
            auto_tags.append("research")
        if "web" in query_lower or "search" in query_lower:
            auto_tags.append("web")
        
        # Add output type tags
        artifacts = res.get("artifacts", [])
        for artifact in artifacts:
            artifact_type = artifact.get("type", "")
            if artifact_type and artifact_type not in auto_tags:
                auto_tags.append(artifact_type)
        
        # Limit to 5 tags max
        auto_tags = auto_tags[:5]
        
        with db() as c:
            c.execute("""INSERT OR REPLACE INTO runs(id,project_id,query,plan_json,result_json,created_at,tags) 
                         VALUES(?,?,?,?,?,?,?)""",
                     (rid, pid, body.query, json.dumps(plan_data), json.dumps(res), int(time.time()), json.dumps(auto_tags)))
        
        # Log success metrics
        duration_ms = (time.time() - start_time) * 1000
        artifacts_created = len(res.get("artifacts", []))
        
        logger.info("omni", "Omni execution completed", 
                   duration_ms=duration_ms,
                   metadata={"artifacts_created": artifacts_created, "run_id": rid})
        
        return {"plan_mode": True, "result": res, "run_id": rid, "project_id": pid}
        
    except Exception as e:
        logger.error("omni", f"Omni execution failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health_check():
    """Enhanced health check with preflight binary and system checks"""
    info = {"ok": True, "warnings": []}
    
    # Binary checks
    info["ffmpeg"] = bool(shutil.which("ffmpeg"))
    info["poppler"] = bool(shutil.which("pdftoppm") or shutil.which("pdftocairo"))
    info["piper"] = bool(shutil.which("piper") or shutil.which("piper-tts"))
    
    # Font checks (for PPT/PDF generation)
    import platform
    if platform.system() == "Darwin":  # macOS
        font_paths = ["/System/Library/Fonts", "/Library/Fonts"]
    else:  # Linux/Windows
        font_paths = ["/usr/share/fonts", "/System/Fonts", "C:\\Windows\\Fonts"]
    
    fonts_available = any(Path(fp).exists() and list(Path(fp).glob("*.ttf")) for fp in font_paths)
    info["fonts"] = fonts_available
    
    if not fonts_available:
        info["warnings"].append("No system fonts found - PDF/PPT generation may fail")
    
    # Disk space check
    try:
        disk_usage = shutil.disk_usage(".")
        free_gb = disk_usage.free / (1024**3)
        info["disk_free_gb"] = round(free_gb, 2)
        
        if free_gb < 1.0:
            info["warnings"].append(f"Low disk space: {free_gb:.1f}GB free")
            info["ok"] = False
    except:
        info["disk_free_gb"] = "unknown"
        info["warnings"].append("Could not check disk space")
    
    # Write permissions check
    try:
        test_file = Path("out/.health_test")
        test_file.parent.mkdir(exist_ok=True)
        test_file.write_text("test")
        test_file.unlink()
        info["write_permissions"] = True
    except:
        info["write_permissions"] = False
        info["warnings"].append("No write permissions in output directory")
        info["ok"] = False
    
    # Active jobs check
    info["active_jobs"] = len(watchdog.get_active_jobs())
    
    return info

# History and Project Management
@app.get("/projects")
def list_projects():
    """List all projects"""
    with db() as c:
        rows = c.execute("SELECT id,name,created_at FROM projects ORDER BY created_at DESC").fetchall()
    if not rows:  # ensure default exists
        with db() as c: 
            c.execute("INSERT OR IGNORE INTO projects(id,name,created_at) VALUES(?,?,?)", 
                     ("default", "My Project", int(time.time())))
        rows = [{"id": "default", "name": "My Project", "created_at": int(time.time())}]
    return {"projects": [dict(r) for r in rows]}

@app.get("/runs")
def list_runs(project_id: str = "default", limit: int = 50, search: Optional[str] = None, tag: Optional[str] = None):
    """List runs for a project with optional search and tag filtering"""
    with db() as c:
        query = """SELECT id,query,created_at,pinned,tags FROM runs WHERE project_id=?"""
        params = [project_id]
        
        # Add search filter
        if search:
            query += " AND query LIKE ?"
            params.append(f"%{search}%")
        
        # Add tag filter  
        if tag:
            query += " AND tags LIKE ?"
            params.append(f'%"{tag}"%')
        
        query += " ORDER BY pinned DESC, created_at DESC LIMIT ?"
        params.append(limit)
        
        rows = c.execute(query, params).fetchall()
        
        # Parse tags for each run
        runs = []
        for row in rows:
            run_dict = dict(row)
            try:
                run_dict["tags"] = json.loads(run_dict.get("tags", "[]"))
            except:
                run_dict["tags"] = []
            runs.append(run_dict)
    
    return {"runs": runs}

@app.get("/runs/{run_id}")
def get_run(run_id: str):
    """Get a specific run by ID"""
    with db() as c:
        r = c.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    return {"run": dict(r) if r else None}

# Pin endpoint moved to retention section
    
@app.delete("/runs/{run_id}")
def delete_run(run_id: str):
    """Delete a run"""
    with db() as c:
        c.execute("DELETE FROM runs WHERE id=?", (run_id,))
    return {"ok": True}

# Sharing System
class ShareRunRequest(BaseModel):
    ttl_hours: int = 72
    passcode: Optional[str] = None

class ShareArtifactRequest(BaseModel):
    path: str
    title: str
    ttl_hours: int = 72
    passcode: Optional[str] = None

@app.post("/share/run/{run_id}")
def share_run(run_id: str, request: ShareRunRequest):
    """Create a shareable link for a run with optional passcode"""
    with db() as c:
        r = c.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if not r: 
        return {"ok": False, "error": "not found"}
    
    token = create_share({"type": "run", "run": dict(r)}, request.ttl_hours, request.passcode)
    return {"ok": True, "url": f"/s/{token}", "protected": bool(request.passcode)}

@app.post("/share/artifact")
def share_artifact(request: ShareArtifactRequest):
    """Create a shareable link for an artifact with optional passcode"""
    import os
    
    # Normalize path to be relative to out dir for the static files mount
    abs_path = Path(request.path)
    if abs_path.is_absolute():
        # Try to make it relative to the out directory
        try:
            rel_path = abs_path.relative_to(Path("out").absolute())
            download_url = f"/files/{rel_path}"
        except ValueError:
            # Path is not under out directory, use as-is
            download_url = f"/files/{abs_path.name}"
    else:
        download_url = f"/files/{request.path}"
    
    payload = {
        "type": "artifact",
        "title": request.title, 
        "path": request.path,
        "download_url": download_url
    }
    
    token = create_share(payload, request.ttl_hours, request.passcode)
    return {"ok": True, "url": f"/s/{token}", "protected": bool(request.passcode)}

@app.get("/s/{token}")
def shared_view(token: str, passcode: Optional[str] = None):
    """View shared content by token with optional passcode"""
    data = load_share(token, passcode)
    if not data: 
        return JSONResponse({"error": "expired or invalid"}, status_code=404)
    
    # If auth is required, return special response
    if data.get("_auth_required"):
        return JSONResponse({"auth_required": True, "message": "Passcode required"}, status_code=401)
    
    return data

# Diagnostics and Observability
@app.get("/diag/logs")
def get_logs(last: int = 200, level: Optional[str] = None, 
             component: Optional[str] = None, request_id: Optional[str] = None):
    """Get structured logs with optional filtering"""
    logs = logger.get_logs(last_n=last, level=level, component=component, request_id=request_id)
    return {"logs": logs, "count": len(logs)}

@app.get("/diag/stats")
def get_log_stats():
    """Get logging and system statistics"""
    log_stats = logger.get_stats()
    
    # Add checkpoint stats
    active_jobs = checkpoint_manager.list_active_jobs()
    checkpoint_stats = {
        "active_jobs": len(active_jobs),
        "total_checkpoints": len(list(Path("data/checkpoints").glob("*.json"))),
        "oldest_active": min([j.created_at for j in active_jobs]) if active_jobs else None
    }
    
    # Add watchdog stats
    watchdog_stats = {
        "active_monitored_jobs": len(watchdog.get_active_jobs()),
        "config": {
            "global_timeout_s": watchdog.config.global_timeout_s,
            "step_timeout_s": watchdog.config.step_timeout_s,
            "max_retries": watchdog.config.max_retries
        }
    }
    
    return {
        "logs": log_stats,
        "checkpoints": checkpoint_stats,
        "watchdog": watchdog_stats
    }

@app.get("/diag/jobs")
def get_active_jobs():
    """Get currently active and checkpointed jobs"""
    active_checkpoints = checkpoint_manager.list_active_jobs()
    monitored_jobs = watchdog.get_active_jobs()
    
    return {
        "checkpointed_jobs": [
            {
                "id": job.job_id,
                "query": job.query,
                "status": job.status,
                "current_step": job.current_step,
                "total_steps": len(job.plan_steps),
                "created_at": job.created_at,
                "updated_at": job.updated_at
            } for job in active_checkpoints
        ],
        "monitored_jobs": monitored_jobs
    }

@app.post("/diag/cleanup")
def cleanup_diagnostics():
    """Clean up old logs, checkpoints, and shares"""
    # Cleanup old checkpoints
    removed_checkpoints = checkpoint_manager.cleanup_old_jobs(max_age_hours=168)  # 1 week
    
    # Cleanup old shares
    from app.share import cleanup_expired_shares
    removed_shares = cleanup_expired_shares()
    
    # Cleanup zombie jobs
    watchdog.cleanup_zombies()
    
    return {
        "removed_checkpoints": removed_checkpoints,
        "removed_shares": removed_shares,
        "cleanup_completed": True
    }

@app.get("/diag/cost/{run_id}")
def get_run_cost(run_id: str):
    """Get cost breakdown for a specific run"""
    from app.cost_tracker import get_run_cost_summary
    return get_run_cost_summary(run_id)

# Retention Management
@app.get("/retention/stats")
def get_retention_stats():
    """Get statistics about files subject to retention policies"""
    return retention_manager.get_retention_stats()

@app.post("/retention/preview")
def preview_retention_cleanup(dry_run: bool = True):
    """Preview what would be cleaned up by retention policies"""
    return retention_manager.apply_all_policies(dry_run=dry_run)

@app.post("/retention/cleanup")
def run_retention_cleanup():
    """Execute retention cleanup policies"""
    return retention_manager.apply_all_policies(dry_run=False)

@app.post("/runs/{run_id}/pin")
def pin_run_enhanced(run_id: str, pin: bool = True):
    """Pin or unpin a run (enhanced to protect artifacts from retention)"""
    with db() as c:
        c.execute("UPDATE runs SET pinned=? WHERE id=?", (1 if pin else 0, run_id))
    
    # Log the pin/unpin action
    logger.info("retention", f"Run {run_id} {'pinned' if pin else 'unpinned'}")
    return {"ok": True, "pinned": pin, "run_id": run_id}

class UpdateRunTagsRequest(BaseModel):
    tags: List[str]

@app.post("/runs/{run_id}/tags")
def update_run_tags(run_id: str, request: UpdateRunTagsRequest):
    """Update tags for a run"""
    # Clean and validate tags
    clean_tags = [tag.strip().lower()[:20] for tag in request.tags if tag.strip()]
    clean_tags = list(set(clean_tags))[:10]  # Max 10 unique tags
    
    with db() as c:
        c.execute("UPDATE runs SET tags=? WHERE id=?", (json.dumps(clean_tags), run_id))
    
    logger.info("tags", f"Updated tags for run {run_id}", metadata={"tags": clean_tags})
    return {"ok": True, "run_id": run_id, "tags": clean_tags}

@app.get("/tags")
def get_all_tags(limit: int = 50):
    """Get all unique tags across runs"""
    with db() as c:
        rows = c.execute("SELECT tags FROM runs WHERE tags != '[]'").fetchall()
    
    tag_counts = {}
    for row in rows:
        try:
            tags = json.loads(row["tags"])
            for tag in tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        except:
            continue
    
    # Sort by usage count
    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
    
    return {"tags": [{"name": tag, "count": count} for tag, count in sorted_tags]}

# Presets Management
class CreatePresetRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    outputs: List[str]
    slides_count: Optional[int] = 10
    minutes: Optional[int] = 8
    chart_kind: Optional[str] = "bar"

@app.get("/presets")
def get_presets():
    """Get all available presets"""
    with db() as c:
        rows = c.execute("""SELECT id,name,description,outputs,settings_json,usage_count 
                           FROM presets ORDER BY usage_count DESC, name ASC""").fetchall()
    
    presets = []
    for row in rows:
        preset = dict(row)
        try:
            preset["outputs"] = json.loads(preset["outputs"])
            preset["settings"] = json.loads(preset["settings_json"])
            del preset["settings_json"]
        except:
            preset["outputs"] = []
            preset["settings"] = {}
        presets.append(preset)
    
    return {"presets": presets}

@app.post("/presets")
def create_preset(request: CreatePresetRequest):
    """Create a new preset"""
    preset_id = uuid.uuid4().hex[:8]
    
    settings = {
        "slides_count": request.slides_count or 10,
        "minutes": request.minutes or 8,
        "chart_kind": request.chart_kind or "bar"
    }
    
    with db() as c:
        c.execute("""INSERT INTO presets(id,name,description,outputs,settings_json,created_at) 
                     VALUES(?,?,?,?,?,?)""",
                 (preset_id, request.name, request.description, json.dumps(request.outputs), 
                  json.dumps(settings), int(time.time())))
    
    logger.info("presets", f"Created preset: {request.name}")
    return {"ok": True, "preset_id": preset_id, "name": request.name}

@app.post("/presets/{preset_id}/use")
def use_preset(preset_id: str, topic: str):
    """Use a preset to generate content"""
    with db() as c:
        preset = c.execute("SELECT * FROM presets WHERE id=?", (preset_id,)).fetchone()
        if not preset:
            raise HTTPException(status_code=404, detail="Preset not found")
        
        # Increment usage count
        c.execute("UPDATE presets SET usage_count = usage_count + 1 WHERE id=?", (preset_id,))
    
    # Parse preset settings
    try:
        outputs = json.loads(preset["outputs"])
        settings = json.loads(preset["settings_json"])
    except:
        outputs = ["brief"]
        settings = {}
    
    # Call compose service
    result = run_compose(
        topic=topic,
        outputs=outputs,
        slides_count=settings.get("slides_count", 10),
        minutes=settings.get("minutes", 8),
        chart_kind=settings.get("chart_kind", "bar")
    )
    
    logger.info("presets", f"Used preset {preset['name']} for topic: {topic}")
    return result

# Citations and Sources
class GetCitationsRequest(BaseModel):
    query: str
    sources: List[Dict[str, Any]]

@app.post("/citations")
def get_citations(request: GetCitationsRequest):
    """Get detailed citations with matched snippets"""
    matches = citations_service.find_citation_matches(
        query=request.query,
        sources=request.sources,
        max_matches=8
    )
    
    citations = []
    for match in matches:
        citations.append({
            "source_id": match.source_id,
            "title": match.title,
            "url": match.url,
            "snippet": match.matched_snippet,
            "relevance": round(match.relevance_score, 3),
            "context_before": match.context_before,
            "context_after": match.context_after
        })
    
    return {"citations": citations, "count": len(citations)}

@app.post("/sources/highlights")
def get_source_highlights(query: str, source_text: str):
    """Get highlighted terms in source text"""
    highlights = citations_service.get_source_highlights(query, source_text)
    return {"highlights": highlights}

# Auto-Push Integrations
@app.get("/integrations/status")
def get_integrations_status():
    """Get status of all auto-push integrations"""
    return auto_push_orchestrator.get_status()

@app.post("/integrations/test")
def test_integrations():
    """Test all configured integrations"""
    return auto_push_orchestrator.test_integrations()

class PushArtifactRequest(BaseModel):
    artifact_id: str
    title: Optional[str] = None
    type: Optional[str] = None
    path: Optional[str] = None
    tags: Optional[List[str]] = None

@app.post("/integrations/push/artifact")
def push_artifact_manually(request: PushArtifactRequest):
    """Manually push a specific artifact to configured integrations"""
    try:
        # Build artifact dict
        artifact = {
            "id": request.artifact_id,
            "title": request.title or "Manual Push",
            "type": request.type or "unknown",
            "path": request.path or ""
        }
        
        # Build run context
        run_context = {
            "query": f"Manual push: {request.title or request.artifact_id}",
            "tags": request.tags or [],
            "created_at": time.strftime('%Y-%m-%d %H:%M:%S'),
            "manual_push": True
        }
        
        result = auto_push_orchestrator.push_artifact(artifact, run_context)
        return result
        
    except Exception as e:
        return {"success": False, "error": str(e)}

# Embeddable Artifacts
@app.get("/embed/{artifact_id}")
def embed_artifact(artifact_id: str):
    """Serve embeddable HTML preview of an artifact"""
    try:
        from artifacts.artifacts import get_artifact_by_id
        artifact = get_artifact_by_id(artifact_id)
        
        if not artifact:
            return HTMLResponse(
                content=f"""
                <html><body style="font-family: sans-serif; text-align: center; padding: 50px;">
                    <h2>Artifact Not Found</h2>
                    <p>The artifact with ID '{artifact_id}' could not be found.</p>
                </body></html>
                """,
                status_code=404
            )
        
        html_content = get_artifact_embed_html(artifact_id)
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        return HTMLResponse(
            content=f"""
            <html><body style="font-family: sans-serif; text-align: center; padding: 50px;">
                <h2>Error Loading Artifact</h2>
                <p>Error: {str(e)}</p>
            </body></html>
            """,
            status_code=500
        )

@app.get("/artifacts/{artifact_id}/embed-code")
def get_embed_code(artifact_id: str, width: int = 640, height: int = 480):
    """Get iframe embed code for an artifact"""
    try:
        from artifacts.artifacts import get_artifact_by_id
        artifact = get_artifact_by_id(artifact_id)
        
        if not artifact:
            return {"error": "Artifact not found"}
        
        embed_code = get_artifact_embed_code(artifact_id, width, height)
        embed_url = f"http://127.0.0.1:8000/embed/{artifact_id}"
        
        return {
            "artifact_id": artifact_id,
            "embed_code": embed_code,
            "embed_url": embed_url,
            "width": width,
            "height": height
        }
        
    except Exception as e:
        return {"error": str(e)}

class PushBriefRequest(BaseModel):
    title: str
    content: str
    tags: Optional[List[str]] = None

@app.post("/integrations/push/brief")
def push_brief_manually(request: PushBriefRequest):
    """Manually push a brief to configured integrations"""
    try:
        result = auto_push_orchestrator.push_brief(
            title=request.title,
            content=request.content,
            tags=request.tags or []
        )
        return result
        
    except Exception as e:
        return {"success": False, "error": str(e)}

# Embeddable Artifacts
@app.get("/embed/{artifact_id}")
def embed_artifact(artifact_id: str):
    """Serve embeddable HTML preview of an artifact"""
    try:
        from artifacts.artifacts import get_artifact_by_id
        artifact = get_artifact_by_id(artifact_id)
        
        if not artifact:
            return HTMLResponse(
                content=f"""
                <html><body style="font-family: sans-serif; text-align: center; padding: 50px;">
                    <h2>Artifact Not Found</h2>
                    <p>The artifact with ID '{artifact_id}' could not be found.</p>
                </body></html>
                """,
                status_code=404
            )
        
        html_content = get_artifact_embed_html(artifact_id)
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        return HTMLResponse(
            content=f"""
            <html><body style="font-family: sans-serif; text-align: center; padding: 50px;">
                <h2>Error Loading Artifact</h2>
                <p>Error: {str(e)}</p>
            </body></html>
            """,
            status_code=500
        )

@app.get("/artifacts/{artifact_id}/embed-code")
def get_embed_code(artifact_id: str, width: int = 640, height: int = 480):
    """Get iframe embed code for an artifact"""
    try:
        from artifacts.artifacts import get_artifact_by_id
        artifact = get_artifact_by_id(artifact_id)
        
        if not artifact:
            return {"error": "Artifact not found"}
        
        embed_code = get_artifact_embed_code(artifact_id, width, height)
        embed_url = f"http://127.0.0.1:8000/embed/{artifact_id}"
        
        return {
            "artifact_id": artifact_id,
            "embed_code": embed_code,
            "embed_url": embed_url,
            "width": width,
            "height": height
        }
        
    except Exception as e:
        return {"error": str(e)}

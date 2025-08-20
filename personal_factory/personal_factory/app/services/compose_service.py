# app/services/compose_service.py
from __future__ import annotations
from typing import List, Dict, Any, Optional
from rag.retriever import retrieve
from agents.generate import generate_answer
from agents.web_enrich import build_web_context_multi
from rag.store import get_chroma_client
from rag.retriever import retrieve_from_collection
from artifacts.artifacts import register_artifact
from exports.pdfs import make_pdf
from exports.slides import make_slides
from exports.sheets import make_pricing_sheet
from exports.charts import make_chart
from exports.podcast import make_podcast
from exports.videos import make_video
import re, os, zipfile, datetime as dt
from pathlib import Path
from integrations.auto_push import auto_push_orchestrator

SAFE_DEFAULTS = ["brief","slides","podcast","zip"]

def run_compose(topic: str,
                outputs: Optional[List[str]] = None,
                slides_count: int = 10,
                minutes: int = 8,
                chart_kind: str = "bar") -> Dict[str,Any]:
    # ---------- normalize inputs ----------
    topic = (topic or "Untitled").strip()
    if not topic:
        topic = "Untitled"
    outs = (outputs or SAFE_DEFAULTS)[:]
    outs = [o.lower() for o in outs]
    # always include brief if any artifact is requested
    if outs and "brief" not in outs:
        outs = ["brief"] + [o for o in outs if o != "brief"]
    try:
        slides_count = int(slides_count)
    except Exception:
        slides_count = 10
    try:
        minutes = int(minutes)
    except Exception:
        minutes = 8

    # ---------- build context (local + web) ----------
    ctx = retrieve(topic, k=8) or []
    web_sources = []
    
    # Enhanced web context building
    try:
        enriched = build_web_context_multi(topic)
        web_sources = enriched.get("sources", [])
        # Merge contexts if web enrichment successful
        if web_sources:
            # Create simple web context from sources
            web_ctx = []
            for source in web_sources[:6]:
                web_ctx.append({
                    "text": source.get("text", ""),
                    "metadata": {
                        "source": source.get("title", "Web Source"),
                        "url": source.get("url", "")
                    },
                    "score": source.get("credibility", 0.5)
                })
            
            # merge + dedupe
            seen, merged = set(), []
            for c in (ctx + web_ctx):
                key = (c["metadata"].get("source",""), c["text"][:120])
                if key in seen: continue
                seen.add(key); merged.append(c)
            ctx = merged[:12]
    except Exception as e:
        print(f"Web enrichment failed: {e}")
        # Continue with local context only

    # ---------- generate single brief ----------
    ans = generate_answer(topic, ctx)
    brief_text = f"# {topic}\n\n## Summary\n{ans.summary}\n\n## Key Steps\n" + \
                 "\n".join([f"- {s}" for s in ans.key_steps])
    if ans.citations:
        brief_text += "\n\n## Sources\n" + "\n".join([f"- {c}" for c in ans.citations])
    if web_sources:
        brief_text += "\n\n## Live Web Links\n" + "\n".join([f"- {s.get('title','')} • {s.get('url','')}"] for s in web_sources)

    artifacts: List[Dict[str,Any]] = []

    # ---------- exporters (each in a try so one failure doesn't 500) ----------
    def safe_register(title, typ, maker):
        # Create draft file immediately
        draft_title = f"{title} (draft)"
        draft_path = None
        
        try:
            # Create draft placeholder
            out_dir = Path("out") / dt.date.today().isoformat()
            out_dir.mkdir(parents=True, exist_ok=True)
            
            slug = re.sub(r'[^A-Za-z0-9_-]+', '_', title)[:40]
            draft_path = out_dir / f"draft_{slug}.{typ}"
            
            # Write minimal draft content
            if typ == "pdf":
                draft_path.write_text(f"Draft: {title}\n\nGenerating content...")
            elif typ == "txt":
                draft_path.write_text(f"# Draft: {title}\n\nContent being generated...")
            else:
                draft_path.write_text(f"Draft placeholder for {title}")
            
            print(f"Created draft: {draft_path}")
            
            # Now attempt actual generation
            p = maker()
            if p:
                # Success - remove draft and use real file
                if draft_path.exists():
                    draft_path.unlink()
                    
                artifact_data = {
                    "title": title, 
                    "type": typ, 
                    "path": str(p), 
                    "pack": "Compose", 
                    "tags_json": [typ, "compose"]
                }
                registered = register_artifact(artifact_data, typ)
                artifacts.append(registered)
            else:
                # Generation failed but we have draft
                artifacts.append({
                    "title": draft_title, 
                    "type": typ, 
                    "path": str(draft_path), 
                    "is_draft": True
                })
                
        except Exception as _e:
            print(f"Exporter {typ} failed: {_e}")
            # Keep draft if it exists, otherwise create error placeholder
            if draft_path and draft_path.exists():
                artifacts.append({
                    "title": draft_title, 
                    "type": typ, 
                    "path": str(draft_path), 
                    "error": str(_e),
                    "is_draft": True
                })
            else:
                artifacts.append({
                    "title": f"{title} (failed)", 
                    "type": typ, 
                    "path": "", 
                    "error": str(_e)
                })

    if "brief" in outs:
        safe_register(f"{topic} – Brief", "pdf", lambda: make_pdf(brief_text, None))
    if "slides" in outs:
        sections = [{"heading":"Overview","bullets":[ans.summary[:180]]}] + \
                   [{"heading":f"Step {i+1}","bullets":[s]} for i,s in enumerate(ans.key_steps[:max(1,slides_count-2)])] + \
                   [{"heading":"Next Steps","bullets":ans.key_steps[-3:]}]
        safe_register(f"{topic} – Slides", "pptx", lambda: make_slides(title=topic, sections=sections[:slides_count]))
    if "sheet" in outs:
        tiers = [{"name":"Starter","price":0,"features":"Basics"},{"name":"Pro","price":49,"features":"Most"},{"name":"Team","price":149,"features":"Team"}]
        safe_register(f"{topic} – Sheet", "xlsx", lambda: make_pricing_sheet(tiers))
    if "chart" in outs:
        # Chart now returns HTML for interactive version
        safe_register(f"{topic} – {chart_kind.title()} Chart", "html", lambda: make_chart(topic, chart_kind))
    if "podcast" in outs:
        safe_register(f"{topic} – Podcast", "mp3", lambda: make_podcast(script=brief_text, minutes=minutes))
    if "video" in outs:
        # Video requires both slides and podcast - generate if needed
        def make_video_wrapper():
            # Find existing slides and audio artifacts
            slides_artifact = None
            audio_artifact = None
            
            for artifact in artifacts:
                if artifact.get("type") == "pptx":
                    slides_artifact = artifact
                elif artifact.get("type") == "mp3":
                    audio_artifact = artifact
            
            # Generate missing components if needed
            slides_path = None
            audio_path = None
            
            if slides_artifact and slides_artifact.get("path"):
                slides_path = slides_artifact["path"]
            else:
                print("Generating slides for video...")
                sections = [{"heading":"Overview","bullets":[ans.summary[:180]]}] + \
                          [{"heading":f"Step {i+1}","bullets":[s]} for i,s in enumerate(ans.key_steps[:max(1,slides_count-2)])] + \
                          [{"heading":"Next Steps","bullets":ans.key_steps[-3:]}]
                slides_path = make_slides(title=topic, sections=sections[:slides_count])
            
            if audio_artifact and audio_artifact.get("path"):
                audio_path = audio_artifact["path"]
            else:
                print("Generating audio for video...")
                audio_path = make_podcast(script=brief_text, minutes=minutes)
            
            if slides_path and audio_path:
                return make_video(slides_path, audio_path, topic)
            return None
        
        safe_register(f"{topic} – Video", "mp4", make_video_wrapper)

    # ---------- optional zip ----------
    zip_path = None
    if "zip" in outs:
        out_dir = Path("out")/dt.date.today().isoformat()
        out_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r'[^A-Za-z0-9_-]+','_', topic)[:60] or "bundle"
        zip_path = out_dir/f"{slug}.bundle.zip"
        try:
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for a in artifacts:
                    p=a.get("path")
                    if p and os.path.exists(p):
                        zf.write(p, arcname=os.path.basename(p))

            artifacts.append(register_artifact({"title": f"{topic} – Bundle", "type":"zip", "path": str(zip_path), "pack":"Compose", "tags_json":["bundle","compose"]}))
        except Exception as e:
            print(f"Zip creation failed: {e}")
            artifacts.append({"title": f"{topic} – Bundle (failed)", "type": "zip", "path": "", "error": str(e)})

    # ---------- auto-push to integrations ----------
    auto_push_results = None
    if auto_push_orchestrator.is_enabled() and artifacts:
        try:
            # Prepare run context for integrations
            run_context = {
                "query": topic,
                "tags": [],  # Auto-generate tags
                "created_at": dt.datetime.now().isoformat(),
                "artifact_count": len(artifacts)
            }
            
            # Auto-generate tags from topic and outputs
            topic_lower = topic.lower()
            if any(word in topic_lower for word in ["research", "study", "analysis"]):
                run_context["tags"].append("research")
            if any(word in topic_lower for word in ["presentation", "slides", "deck"]):
                run_context["tags"].append("presentation")
            if any(word in topic_lower for word in ["business", "strategy", "market"]):
                run_context["tags"].append("business")
            
            # Add output types as tags
            for artifact in artifacts:
                artifact_type = artifact.get("type", "")
                if artifact_type and artifact_type not in run_context["tags"]:
                    run_context["tags"].append(artifact_type)
            
            # Push all non-draft artifacts
            pushable_artifacts = [a for a in artifacts if not a.get("is_draft", False) and a.get("path")]
            
            if pushable_artifacts:
                auto_push_results = auto_push_orchestrator.push_multiple_artifacts(
                    pushable_artifacts, 
                    run_context
                )
                print(f"Auto-push results: {auto_push_results.get('artifacts_pushed', 0)}/{auto_push_results.get('artifacts_processed', 0)} artifacts pushed")
        except Exception as e:
            print(f"Auto-push failed: {e}")
            auto_push_results = {"success": False, "error": str(e)}

    result = {
        "ok": True, 
        "topic": topic, 
        "created": len([a for a in artifacts if a.get("path")]),
        "artifacts": artifacts, 
        "zip_path": str(zip_path) if zip_path else None
    }
    
    # Include auto-push results if attempted
    if auto_push_results:
        result["auto_push"] = auto_push_results
    
    return result

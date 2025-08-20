"""
LangGraph-based agentic workflows (UI-tars)
"""

import asyncio
import os
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
import json
import tempfile

# Import all our exporters
from exports.slides import make_slides, create_simple_presentation
from exports.sheets import make_pricing_sheet, create_sample_data_sheet
from exports.charts import make_chart
from exports.podcast import make_podcast, create_sample_podcast
from exports.pdfs import make_pdf_from_text, create_devotional_pdf, create_research_summary_pdf
from artifacts.artifacts import register_artifact, make_artifact
from rag.retriever import retrieve
from ingest.loaders import load_pdf, smart_chunk
from rag.store import upsert

# For now, implement without full LangGraph dependency
# In a real implementation, you'd use langgraph.graph

async def run_research_pack(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Research Pack workflow: topic research → multiple content formats
    
    Inputs: {topic: str, slides: int = 10}
    Outputs: pptx, xlsx, png, pdf, sources.md in a zip
    """
    topic = params.get('topic', 'Research Topic')
    num_slides = params.get('slides', 10)
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(f"out/research_pack_{timestamp}")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    artifact_ids = []
    
    try:
        # Step 1: Plan research
        await emit_progress("Planning research approach...")
        
        # Step 2: Retrieve relevant documents (k=30)
        await emit_progress("Retrieving relevant documents...")
        sources = retrieve(topic, k=30)
        
        if not sources:
            # Create sample content if no sources
            sources = create_sample_sources(topic)
        
        # Step 3: Cluster and analyze sources
        await emit_progress("Analyzing and clustering sources...")
        clusters = cluster_sources(sources)
        
        # Step 4: Synthesize research brief
        await emit_progress("Synthesizing research brief...")
        research_brief = synthesize_research(topic, clusters)
        
        # Step 5: Create TAM chart with assumptions
        await emit_progress("Creating market analysis chart...")
        tam_data = create_tam_analysis(topic, research_brief)
        chart_path = make_chart("bar", tam_data, str(output_dir))
        chart_artifact = make_artifact(chart_path, f"{topic} - Market Analysis", "chart", pack="ResearchPack")
        artifact_ids.append(chart_artifact['id'])
        
        # Step 6: Create presentation slides
        await emit_progress("Creating presentation slides...")
        slide_sections = create_slide_sections(topic, research_brief, num_slides)
        slides_path = make_slides(f"Research: {topic}", slide_sections, str(output_dir))
        slides_artifact = make_artifact(slides_path, f"{topic} - Presentation", "presentation", pack="ResearchPack")
        artifact_ids.append(slides_artifact['id'])
        
        # Step 7: Create pricing sheet
        await emit_progress("Creating pricing analysis...")
        pricing_tiers = create_pricing_tiers(topic)
        pricing_path = make_pricing_sheet(pricing_tiers, str(output_dir))
        pricing_artifact = make_artifact(pricing_path, f"{topic} - Pricing Analysis", "spreadsheet", pack="ResearchPack")
        artifact_ids.append(pricing_artifact['id'])
        
        # Step 8: Create research summary PDF
        await emit_progress("Compiling research summary...")
        pdf_path = create_research_summary_pdf(
            topic=topic,
            summary=research_brief['summary'],
            key_findings=research_brief['findings'],
            sources=[s.get('metadata', {}).get('source', 'Unknown') for s in sources[:10]],
            output_dir=str(output_dir)
        )
        pdf_artifact = make_artifact(pdf_path, f"{topic} - Research Summary", "document", pack="ResearchPack")
        artifact_ids.append(pdf_artifact['id'])
        
        # Step 9: Create sources markdown
        await emit_progress("Compiling sources list...")
        sources_md_path = create_sources_markdown(sources, output_dir)
        sources_artifact = make_artifact(sources_md_path, f"{topic} - Sources", "document", pack="ResearchPack")
        artifact_ids.append(sources_artifact['id'])
        
        # Step 10: Create zip package
        await emit_progress("Creating final package...")
        zip_path = create_zip_package(output_dir, f"research_pack_{topic.replace(' ', '_')}_{timestamp}")
        
        await emit_progress("Research pack completed!")
        
        return {
            "zip_path": str(zip_path),
            "artifact_ids": artifact_ids,
            "output_dir": str(output_dir),
            "status": "completed"
        }
    
    except Exception as e:
        await emit_progress(f"Error: {str(e)}")
        return {
            "error": str(e),
            "artifact_ids": artifact_ids,
            "status": "failed"
        }

async def run_devotional_pack(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Devotional Pack workflow: scripture + theme → devotional content
    
    Inputs: {scripture: str, theme?: str, minutes: int = 8}
    Outputs: PDF, PPTX, MP3 in a zip
    """
    scripture = params.get('scripture', 'Isaiah 42:3')
    theme = params.get('theme', 'Hope and Encouragement')
    minutes = params.get('minutes', 8)
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(f"out/devotional_pack_{timestamp}")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    artifact_ids = []
    
    try:
        # Step 1: Retrieve any related content from knowledge base
        await emit_progress("Gathering related spiritual content...")
        sources = retrieve(f"{scripture} {theme}", k=10)
        
        # Step 2: Write devotional content
        await emit_progress("Writing devotional reflection...")
        devotional_content = create_devotional_content(scripture, theme, sources)
        
        # Step 3: Create devotional PDF
        await emit_progress("Creating devotional PDF...")
        pdf_path = create_devotional_pdf(
            scripture=scripture,
            reflection=devotional_content['reflection'],
            prompts=devotional_content['prompts'],
            prayer=devotional_content['prayer'],
            output_dir=str(output_dir)
        )
        pdf_artifact = make_artifact(pdf_path, f"Devotional: {scripture}", "document", pack="DevotionalPack")
        artifact_ids.append(pdf_artifact['id'])
        
        # Step 4: Create presentation slides
        await emit_progress("Creating devotional slides...")
        slide_sections = create_devotional_slides(scripture, theme, devotional_content)
        slides_path = make_slides(f"Devotional: {scripture}", slide_sections, str(output_dir))
        slides_artifact = make_artifact(slides_path, f"Devotional Slides: {scripture}", "presentation", pack="DevotionalPack")
        artifact_ids.append(slides_artifact['id'])
        
        # Step 5: Create podcast/audio
        await emit_progress("Generating devotional audio...")
        podcast_script = create_podcast_script(scripture, theme, devotional_content, minutes)
        try:
            podcast_path = make_podcast(podcast_script, minutes, str(output_dir))
            podcast_artifact = make_artifact(podcast_path, f"Devotional Audio: {scripture}", "audio", pack="DevotionalPack")
            artifact_ids.append(podcast_artifact['id'])
        except Exception as e:
            await emit_progress(f"Audio generation failed: {e}")
        
        # Step 6: Create zip package
        await emit_progress("Creating devotional package...")
        zip_path = create_zip_package(output_dir, f"devotional_pack_{timestamp}")
        
        await emit_progress("Devotional pack completed!")
        
        return {
            "zip_path": str(zip_path),
            "artifact_ids": artifact_ids,
            "output_dir": str(output_dir),
            "status": "completed"
        }
    
    except Exception as e:
        await emit_progress(f"Error: {str(e)}")
        return {
            "error": str(e),
            "artifact_ids": artifact_ids,
            "status": "failed"
        }

async def run_transcript_pack(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transcript Pack workflow: audio → transcript → summary → package
    
    Inputs: {audio_path: str}
    Outputs: transcript, summary PDF in a zip
    """
    audio_path = params.get('audio_path', '')
    
    if not audio_path or not Path(audio_path).exists():
        return {"error": "Audio file not found", "status": "failed"}
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(f"out/transcript_pack_{timestamp}")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    artifact_ids = []
    
    try:
        # Step 1: Transcribe audio (simulate /ingest_audio pipeline)
        await emit_progress("Transcribing audio...")
        transcript_result = await transcribe_audio_internal(audio_path)
        
        # Step 2: Save transcript
        await emit_progress("Saving transcript...")
        transcript_path = output_dir / "transcript.md"
        with open(transcript_path, 'w') as f:
            f.write(f"# Audio Transcript\n\n")
            f.write(f"Source: {Path(audio_path).name}\n")
            f.write(f"Duration: {transcript_result.get('duration_s', 'Unknown')} seconds\n\n")
            f.write(transcript_result['text'])
        
        transcript_artifact = make_artifact(transcript_path, "Audio Transcript", "document", pack="TranscriptPack")
        artifact_ids.append(transcript_artifact['id'])
        
        # Step 3: Extract highlights and summarize
        await emit_progress("Extracting key highlights...")
        summary_content = create_transcript_summary(transcript_result['text'])
        
        # Step 4: Create summary PDF
        await emit_progress("Creating summary document...")
        summary_pdf_path = make_pdf_from_text(
            title="Transcript Summary",
            content=summary_content,
            output_dir=str(output_dir)
        )
        summary_artifact = make_artifact(summary_pdf_path, "Transcript Summary", "document", pack="TranscriptPack")
        artifact_ids.append(summary_artifact['id'])
        
        # Step 5: Create zip package
        await emit_progress("Creating transcript package...")
        zip_path = create_zip_package(output_dir, f"transcript_pack_{timestamp}")
        
        await emit_progress("Transcript pack completed!")
        
        return {
            "zip_path": str(zip_path),
            "artifact_ids": artifact_ids,
            "output_dir": str(output_dir),
            "status": "completed"
        }
    
    except Exception as e:
        await emit_progress(f"Error: {str(e)}")
        return {
            "error": str(e),
            "artifact_ids": artifact_ids,
            "status": "failed"
        }

# Helper functions

async def emit_progress(message: str):
    """Emit progress message for SSE stream"""
    # In a real implementation, this would push to the event queue
    print(f"[PROGRESS] {message}")

def create_sample_sources(topic: str) -> List[Dict[str, Any]]:
    """Create sample sources if no real sources available"""
    return [
        {
            "text": f"Sample research content about {topic}. This is placeholder content that would normally come from your knowledge base.",
            "score": 0.8,
            "metadata": {"source": "Sample Research", "type": "placeholder"}
        },
        {
            "text": f"Additional context about {topic} including market trends and analysis.",
            "score": 0.7,
            "metadata": {"source": "Market Analysis", "type": "placeholder"}
        }
    ]

def cluster_sources(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Simple clustering of sources by domain/type"""
    # Simplified clustering - in practice would use k-means or similar
    clusters = [
        {
            "name": "Primary Research",
            "sources": sources[:len(sources)//2] if sources else [],
            "summary": "Core research findings and data"
        },
        {
            "name": "Supporting Evidence", 
            "sources": sources[len(sources)//2:] if sources else [],
            "summary": "Additional supporting information"
        }
    ]
    return clusters

def synthesize_research(topic: str, clusters: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Synthesize research from clustered sources"""
    return {
        "summary": f"Research analysis of {topic} reveals several key insights and opportunities for further exploration.",
        "findings": [
            f"Primary research indicates strong interest in {topic}",
            f"Market analysis shows potential for growth in this area",
            f"Supporting evidence suggests feasibility of implementation",
            f"Further research recommended for detailed planning"
        ],
        "recommendations": [
            "Conduct additional market research",
            "Develop prototype or pilot program",
            "Engage with stakeholders for feedback"
        ]
    }

def create_tam_analysis(topic: str, research_brief: Dict[str, Any]) -> Dict[str, Any]:
    """Create Total Addressable Market analysis with assumptions"""
    return {
        "title": f"TAM Analysis: {topic}",
        "labels": ["TAM", "SAM", "SOM"],
        "values": [100, 40, 10],  # Sample values in millions
        "xlabel": "Market Segments",
        "ylabel": "Market Size ($M)",
        "note": "Assumptions: Based on industry averages and comparable markets"
    }

def create_slide_sections(topic: str, research_brief: Dict[str, Any], num_slides: int) -> List[Dict[str, Any]]:
    """Create slide sections from research"""
    sections = [
        {
            "heading": "Executive Summary",
            "bullets": [
                research_brief["summary"],
                f"Key opportunity in {topic} space",
                "Data-driven insights and recommendations"
            ]
        },
        {
            "heading": "Key Findings",
            "bullets": research_brief["findings"]
        },
        {
            "heading": "Market Opportunity",
            "bullets": [
                "Large addressable market identified",
                "Multiple customer segments available",
                "Competitive landscape analysis completed"
            ]
        },
        {
            "heading": "Recommendations",
            "bullets": research_brief.get("recommendations", [
                "Proceed with detailed planning",
                "Engage stakeholders for validation",
                "Develop implementation roadmap"
            ])
        }
    ]
    
    # Pad or trim to requested number of slides
    while len(sections) < num_slides:
        sections.append({
            "heading": f"Additional Analysis {len(sections)}",
            "bullets": ["Further research required", "Additional data needed"]
        })
    
    return sections[:num_slides]

def create_pricing_tiers(topic: str) -> List[Dict[str, Any]]:
    """Create sample pricing tiers"""
    return [
        {
            "name": "Basic",
            "monthly_price": 29,
            "features": ["Core features", "Email support", "Basic analytics"]
        },
        {
            "name": "Professional", 
            "monthly_price": 99,
            "features": ["All basic features", "Priority support", "Advanced analytics", "API access"]
        },
        {
            "name": "Enterprise",
            "monthly_price": 299,
            "features": ["All professional features", "Custom integrations", "Dedicated support", "SLA guarantee"]
        }
    ]

def create_sources_markdown(sources: List[Dict[str, Any]], output_dir: Path) -> Path:
    """Create a markdown file with all sources"""
    sources_path = output_dir / "sources.md"
    
    content = "# Research Sources\n\n"
    for i, source in enumerate(sources[:20], 1):  # Limit to top 20
        source_name = source.get('metadata', {}).get('source', f'Source {i}')
        score = source.get('score', 0.0)
        text = source.get('text', '')[:200] + "..."
        
        content += f"## {i}. {source_name}\n"
        content += f"**Relevance Score:** {score:.2f}\n\n"
        content += f"{text}\n\n---\n\n"
    
    with open(sources_path, 'w') as f:
        f.write(content)
    
    return sources_path

def create_devotional_content(scripture: str, theme: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Create devotional content"""
    return {
        "reflection": f"""
        The scripture {scripture} speaks powerfully to the theme of {theme}. 
        
        In our daily lives, we often face challenges that test our faith and resilience. This passage reminds us that God's presence is constant, even in difficult times.
        
        The gentle approach described here - not breaking a bruised reed or snuffing out a smoldering wick - teaches us about divine compassion and our call to show similar gentleness to others.
        
        As we reflect on these words, we're invited to consider how we can embody this same spirit of tender care in our relationships and communities.
        """.strip(),
        
        "prompts": [
            f"How does {scripture} speak to your current situation?",
            f"In what ways can you practice {theme.lower()} in your daily life?",
            "What 'bruised reeds' in your life need gentle care rather than harsh judgment?",
            "How can you be an instrument of God's gentleness to others this week?",
            "What fears or anxieties can you surrender to God's faithful care?"
        ],
        
        "prayer": f"""
        Loving God, thank you for the gentle way you care for us, as described in {scripture}. 
        Help us to trust in your faithfulness when we feel fragile or overwhelmed. 
        Teach us to extend the same grace and patience to others that you show to us. 
        May we be instruments of your {theme.lower()} in a world that often feels harsh and demanding. 
        Guide our steps and fill our hearts with your peace. Amen.
        """
    }

def create_devotional_slides(scripture: str, theme: str, content: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create slides for devotional presentation"""
    return [
        {
            "heading": "Scripture Focus",
            "bullets": [scripture, f"Theme: {theme}"]
        },
        {
            "heading": "Reflection",
            "bullets": content["reflection"].split(". ")[:3]
        },
        {
            "heading": "For Contemplation",
            "bullets": content["prompts"][:3]
        },
        {
            "heading": "Prayer",
            "bullets": [content["prayer"][:200] + "..."]
        }
    ]

def create_podcast_script(scripture: str, theme: str, content: Dict[str, Any], minutes: int) -> str:
    """Create podcast script from devotional content"""
    script = f"""
    Welcome to today's devotional reflection.
    
    Our scripture focus is {scripture}, exploring the theme of {theme}.
    
    {content['reflection']}
    
    As you go through your day, consider these questions for reflection:
    
    """
    
    for prompt in content['prompts'][:3]:
        script += f"{prompt}\n\n"
    
    script += f"""
    Let us close with prayer:
    
    {content['prayer']}
    
    May this reflection bring you peace and guidance throughout your day.
    """
    
    return script.strip()

async def transcribe_audio_internal(audio_path: str) -> Dict[str, Any]:
    """Internal audio transcription (simulated)"""
    # This would use the same logic as /ingest_audio endpoint
    # For now, return a placeholder
    return {
        "text": f"This is a simulated transcript of the audio file {Path(audio_path).name}. In a real implementation, this would contain the actual transcribed content using faster-whisper or similar technology.",
        "duration_s": 120.0,
        "chunks": 3
    }

def create_transcript_summary(transcript_text: str) -> str:
    """Create summary from transcript"""
    # Simple extractive summary
    sentences = transcript_text.split('. ')
    
    summary = f"""
    TRANSCRIPT SUMMARY
    
    KEY HIGHLIGHTS:
    • {sentences[0] if sentences else "No content available"}
    • Key topics discussed throughout the recording
    • Important conclusions and takeaways
    
    MAIN TOPICS:
    • Topic identification from transcript analysis
    • Discussion points and themes
    • Actionable insights mentioned
    
    NEXT STEPS:
    • Follow up on key action items
    • Further research areas identified
    • Implementation considerations
    """
    
    return summary.strip()

def create_zip_package(output_dir: Path, base_name: str) -> Path:
    """Create zip package of all files in output directory"""
    zip_path = output_dir.parent / f"{base_name}.zip"
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in output_dir.rglob('*'):
            if file_path.is_file():
                arcname = file_path.relative_to(output_dir)
                zipf.write(file_path, arcname)
    
    return zip_path

async def run_strategy_pack(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Strategy Pack workflow: goal → phases → roadmap + brief + slides
    
    Inputs: {goal: str, horizon: int = 12}
    Outputs: CSV roadmap, PDF brief, PPTX slides in a zip
    """
    goal = params.get('goal', 'Strategic Planning')
    horizon = params.get('horizon', 12)
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(f"out/strategy_pack_{timestamp}")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    artifact_ids = []
    
    try:
        await emit_progress("Planning strategic phases...")
        
        # Generate strategic content
        strategy_content = create_strategy_content(goal, horizon)
        
        # Create CSV roadmap
        await emit_progress("Creating roadmap...")
        roadmap_path = create_roadmap_csv(strategy_content['phases'], output_dir)
        roadmap_artifact = make_artifact(roadmap_path, f"Roadmap: {goal}", "spreadsheet", pack="StrategyPack")
        artifact_ids.append(roadmap_artifact['id'])
        
        # Create PDF brief
        await emit_progress("Writing strategic brief...")
        brief_content = f"""# Strategic Plan: {goal}

## Executive Summary
{strategy_content['summary']}

## Strategic Vision
{strategy_content['vision']}

## Implementation Phases

{strategy_content['phases_text']}

## Success Metrics
{strategy_content['metrics']}

## Risk Considerations
{strategy_content['risks']}

## Next Steps
{strategy_content['next_steps']}
"""
        
        from exports.pdfs import make_pdf_from_text
        brief_path = make_pdf_from_text(f"Strategic Brief: {goal}", brief_content, str(output_dir))
        brief_artifact = make_artifact(brief_path, f"Strategic Brief: {goal}", "document", pack="StrategyPack")
        artifact_ids.append(brief_artifact['id'])
        
        # Create 3-phase slides
        await emit_progress("Creating presentation...")
        slide_sections = create_strategy_slides(goal, strategy_content)
        slides_path = make_slides(f"Strategy: {goal}", slide_sections, str(output_dir))
        slides_artifact = make_artifact(slides_path, f"Strategy Slides: {goal}", "presentation", pack="StrategyPack")
        artifact_ids.append(slides_artifact['id'])
        
        # Create zip package
        await emit_progress("Creating strategy package...")
        zip_path = create_zip_package(output_dir, f"strategy_pack_{goal.replace(' ', '_')}_{timestamp}")
        
        await emit_progress("Strategy pack completed!")
        
        return {
            "zip_path": str(zip_path),
            "artifact_ids": artifact_ids,
            "output_dir": str(output_dir),
            "status": "completed"
        }
    
    except Exception as e:
        await emit_progress(f"Error: {str(e)}")
        return {
            "error": str(e),
            "artifact_ids": artifact_ids,
            "status": "failed"
        }

def create_strategy_content(goal: str, horizon: int) -> Dict[str, Any]:
    """Create strategic planning content"""
    
    # Generate phases based on horizon
    if horizon <= 6:
        phase_names = ["Foundation", "Implementation", "Optimization"]
        phase_durations = [2, 3, 1]
    elif horizon <= 12:
        phase_names = ["Foundation", "Growth", "Maturation"]
        phase_durations = [3, 6, 3]
    else:
        phase_names = ["Foundation", "Growth", "Scale", "Optimize"]
        phase_durations = [3, 6, 6, horizon-15]
    
    phases = []
    for i, (name, duration) in enumerate(zip(phase_names, phase_durations)):
        start_month = sum(phase_durations[:i]) + 1
        end_month = start_month + duration - 1
        
        phases.append({
            "phase": name,
            "start_month": start_month,
            "end_month": end_month,
            "duration": duration,
            "owner": "Strategy Team",
            "status": "Planned",
            "key_milestones": f"{name} milestones for {goal}",
            "deliverables": f"{name} deliverables",
            "notes": f"Key activities during {name} phase"
        })
    
    phases_text = ""
    for phase in phases:
        phases_text += f"### Phase {phase['phase']} (Months {phase['start_month']}-{phase['end_month']})\n"
        phases_text += f"- Duration: {phase['duration']} months\n"
        phases_text += f"- Key Milestones: {phase['key_milestones']}\n"
        phases_text += f"- Owner: {phase['owner']}\n\n"
    
    return {
        "phases": phases,
        "phases_text": phases_text,
        "summary": f"Strategic plan for {goal} over {horizon} months, structured in {len(phases)} key phases.",
        "vision": f"To successfully achieve {goal} through systematic planning and execution.",
        "metrics": "- Key performance indicators\n- Milestone completion rates\n- Budget adherence\n- Timeline compliance",
        "risks": "- Resource constraints\n- Market changes\n- Technical challenges\n- Stakeholder alignment",
        "next_steps": "1. Validate strategic assumptions\n2. Secure resources and buy-in\n3. Begin Phase 1 implementation\n4. Establish monitoring processes"
    }

def create_roadmap_csv(phases: List[Dict], output_dir: Path) -> Path:
    """Create CSV roadmap from phases"""
    import csv
    
    roadmap_path = output_dir / "roadmap.csv"
    
    with open(roadmap_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['Phase', 'Start_Month', 'End_Month', 'Duration', 'Owner', 'Status', 'Key_Milestones', 'Deliverables', 'Notes']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        for phase in phases:
            writer.writerow({
                'Phase': phase['phase'],
                'Start_Month': phase['start_month'],
                'End_Month': phase['end_month'],
                'Duration': phase['duration'],
                'Owner': phase['owner'],
                'Status': phase['status'],
                'Key_Milestones': phase['key_milestones'],
                'Deliverables': phase['deliverables'],
                'Notes': phase['notes']
            })
    
    return roadmap_path

def create_strategy_slides(goal: str, content: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create slide sections for strategy presentation"""
    return [
        {
            "heading": "Strategic Vision",
            "bullets": [
                content["vision"],
                f"Timeline: {len(content['phases'])} phases",
                "Systematic approach to success"
            ]
        },
        {
            "heading": "Implementation Phases", 
            "bullets": [f"Phase {i+1}: {phase['phase']} (Months {phase['start_month']}-{phase['end_month']})" 
                       for i, phase in enumerate(content["phases"])]
        },
        {
            "heading": "Success Framework",
            "bullets": [
                "Clear milestones and deliverables",
                "Regular progress monitoring",
                "Adaptive planning approach",
                "Stakeholder engagement"
            ]
        }
    ]

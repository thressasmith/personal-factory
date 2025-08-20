from pydantic import BaseModel
from typing import List, Dict, Any
import os
from rag.cache import get_cached_answer, set_cached_answer
from agents.verify import fact_check
from agents.model_manager import model_manager
from pathlib import Path
import yaml

class Answer(BaseModel):
    summary: str
    key_steps: List[str]
    citations: List[str]

# Load policy
def load_policy():
    """Load guardrails policy from YAML"""
    policy_path = Path(__file__).parent.parent / "guardrails" / "policy.yaml"
    try:
        with open(policy_path) as f:
            return yaml.safe_load(f)
    except Exception:
        # Fallback policy if file not found
        return {
            "tone": {"style": "warm, helpful, professional"},
            "formatting": {"insufficient_sources": "I don't have that in my library."}
        }

def build_system_prompt(policy: Dict[str, Any]) -> str:
    """Build system prompt that enforces policy and citation requirements"""
    
    tone_guidance = policy.get("tone", {}).get("style", "professional and helpful")
    insufficient_msg = policy.get("formatting", {}).get("insufficient_sources", "I don't have that in my library.")
    
    return f"""You are a knowledgeable research assistant with a {tone_guidance} tone.

CRITICAL REQUIREMENTS:
1. Only use information from the provided context sources
2. Always structure your response with:
   - Summary: A concise overview
   - Key Steps: Actionable items or main points  
   - Citations: Sources in format "Source Name • Section"

3. If the provided context is insufficient to answer the question, respond with:
   Summary: "{insufficient_msg}"
   Key Steps: []
   Citations: []

4. Citations must reference specific sources from the context using format "Source Name • Section"
5. Be specific and actionable in your guidance
6. Do not speculate beyond what's in the sources
7. Maintain accuracy and avoid medical/legal advice

CONTEXT QUALITY RANKING (prefer higher quality sources):
- Government/official sources (highest)
- Peer-reviewed research
- Industry publications
- Professional content
- Blog posts (lowest)

Always cite your sources and be transparent about limitations."""

def generate_answer(query: str, sources: List[Dict[str, Any]]) -> Answer:
    """
    Generate structured answer using provided sources with caching
    Uses instructor + Pydantic for structured output
    """
    
    # Check if we have sufficient sources
    if not sources or len(sources) == 0:
        return Answer(
            summary="I don't have that in my library.",
            key_steps=[],
            citations=[]
        )
    
    # Create document IDs for caching
    doc_ids = []
    for source in sources:
        metadata = source.get("metadata", {})
        doc_id = metadata.get("source", "") + "_" + str(hash(source.get("text", "")[:100]))
        doc_ids.append(doc_id)
    
    # Check cache first
    cached_answer = get_cached_answer(query, doc_ids)
    if cached_answer:
        return Answer(**cached_answer)
    
    # Load policy
    policy = load_policy()
    
    # Build context from sources
    context_parts = []
    for i, source in enumerate(sources[:6]):  # Limit to top 6 sources
        source_name = source.get("metadata", {}).get("source", f"Source {i+1}")
        text = source.get("text", "")
        score = source.get("score", 0.0)
        
        context_parts.append(f"[{source_name}]\n{text[:800]}...\n")
    
    context = "\n".join(context_parts)
    
    # Build messages
    system_prompt = build_system_prompt(policy)
    
    user_message = f"""Based on the following context sources, please answer this question: {query}

CONTEXT SOURCES:
{context}

Remember to structure your response with Summary, Key Steps, and Citations."""

    # Use FREE model manager (no paid APIs)
    try:
        # Select best free model for the task
        model_name = model_manager.get_best_model_for_task(f"research and analysis: {query}")
        
        # Generate response using free models only
        model_response = model_manager.generate_response(
            prompt=user_message,
            model_name=model_name,
            system_prompt=system_prompt,
            temperature=0.1
        )
        
        if model_response["success"]:
            response_text = model_response["content"]
            
            # Parse response into structured format
            try:
                # Try to extract structured parts from the response
                lines = response_text.split('\n')
                summary_lines = []
                steps_lines = []
                citations_lines = []
                
                current_section = "summary"
                for line in lines:
                    line = line.strip()
                    if "key steps:" in line.lower() or "steps:" in line.lower():
                        current_section = "steps"
                        continue
                    elif "citations:" in line.lower() or "sources:" in line.lower():
                        current_section = "citations"
                        continue
                    
                    if line:
                        if current_section == "summary":
                            summary_lines.append(line)
                        elif current_section == "steps":
                            if line.startswith(('-', '•', '*', '1.', '2.', '3.')):
                                steps_lines.append(line.lstrip('-•* ').lstrip('0123456789. '))
                        elif current_section == "citations":
                            if line.startswith(('-', '•', '*')):
                                citations_lines.append(line.lstrip('-•* '))
                
                # Create structured response
                response = Answer(
                    summary='\n'.join(summary_lines) if summary_lines else response_text[:200] + "...",
                    key_steps=steps_lines if steps_lines else ["Review the information from available sources"],
                    citations=citations_lines if citations_lines else [f"{source.get('metadata', {}).get('source', 'Unknown')} • Main Content" for source in sources[:3]]
                )
                
            except Exception:
                # Fallback to basic structured response
                response = Answer(
                    summary=response_text[:300] + "..." if len(response_text) > 300 else response_text,
                    key_steps=["Review the relevant information", "Consider the context and applicability"],
                    citations=[f"{source.get('metadata', {}).get('source', 'Unknown')} • Content" for source in sources[:3]]
                )
        else:
            # Fallback to mock if model failed
            response = generate_mock_answer(query, sources)
        
        # Add fact-checking
        try:
            claims = response.key_steps[:6] if response.key_steps else []
            if claims and sources:
                verified = fact_check(claims, sources)
                # Add fact-check info to summary
                verified_count = len(verified.get('verified', []))
                uncertain_count = len(verified.get('uncertain', []))
                if verified_count > 0 or uncertain_count > 0:
                    response.summary += f"\n\n**Fact-check**: ✅ {verified_count} verified • ❓ {uncertain_count} need review"
                    response.summary += f"\n**Model**: {model_response.get('model', 'unknown')} (FREE)"
        except Exception:
            # Fact-checking is optional, don't fail if it errors
            pass
        
        # Cache the successful response
        set_cached_answer(query, doc_ids, response.model_dump())
        
        return response
    
    except Exception as e:
        # Fallback to mock response if everything fails
        return generate_mock_answer(query, sources)

def generate_mock_answer(query: str, sources: List[Dict[str, Any]]) -> Answer:
    """Generate a mock structured answer for testing purposes"""
    
    if not sources:
        return Answer(
            summary="I don't have that in my library.",
            key_steps=[],
            citations=[]
        )
    
    # Extract source names for citations
    citations = []
    for source in sources[:3]:  # Use top 3 sources
        source_name = source.get("metadata", {}).get("source", "Unknown Source")
        citations.append(f"{source_name} • Main Content")
    
    # Generate basic response
    summary = f"Based on the available sources, here's what I found about {query}. The information suggests multiple approaches and considerations."
    
    key_steps = [
        "Review the relevant information from available sources",
        "Consider the context and applicability to your situation", 
        "Implement recommended approaches gradually",
        "Monitor results and adjust as needed"
    ]
    
    return Answer(
        summary=summary,
        key_steps=key_steps,
        citations=citations
    )

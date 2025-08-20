# app/citations.py - Citations and source matching service
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from rag.store import get_chroma_client
from rag.retriever import retrieve

@dataclass
class CitationMatch:
    source_id: str
    title: str
    url: Optional[str]
    matched_snippet: str
    relevance_score: float
    context_before: str = ""
    context_after: str = ""

class CitationsService:
    def __init__(self):
        self.chroma = get_chroma_client()
    
    def find_citation_matches(self, query: str, sources: List[Dict[str, Any]], max_matches: int = 5) -> List[CitationMatch]:
        """Find and extract matched snippets from sources for a given query"""
        matches = []
        
        query_terms = self._extract_query_terms(query)
        
        for source in sources[:max_matches]:
            try:
                match = self._create_citation_match(source, query_terms)
                if match:
                    matches.append(match)
            except Exception as e:
                # Skip problematic sources
                continue
        
        # Sort by relevance score
        matches.sort(key=lambda x: x.relevance_score, reverse=True)
        return matches[:max_matches]
    
    def _extract_query_terms(self, query: str) -> List[str]:
        """Extract meaningful terms from query for matching"""
        # Remove common stop words and extract meaningful terms
        stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "is", "are", "was", "were", "be", "been", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should"}
        
        # Split and clean terms
        terms = re.findall(r'\b[a-zA-Z]{3,}\b', query.lower())
        meaningful_terms = [term for term in terms if term not in stop_words and len(term) >= 3]
        
        return meaningful_terms[:10]  # Limit to top 10 terms
    
    def _create_citation_match(self, source: Dict[str, Any], query_terms: List[str]) -> Optional[CitationMatch]:
        """Create a citation match from a source document"""
        text = source.get("text", "")
        metadata = source.get("metadata", {})
        
        if not text:
            return None
        
        # Find best matching snippet
        snippet, score, context_before, context_after = self._find_best_snippet(text, query_terms)
        
        if score < 0.1:  # Minimum relevance threshold
            return None
        
        return CitationMatch(
            source_id=metadata.get("id", "unknown"),
            title=metadata.get("title", metadata.get("source", "Unknown Source")),
            url=metadata.get("url", metadata.get("source", "")),
            matched_snippet=snippet,
            relevance_score=score,
            context_before=context_before,
            context_after=context_after
        )
    
    def _find_best_snippet(self, text: str, query_terms: List[str], snippet_length: int = 200) -> tuple:
        """Find the best matching snippet in the text"""
        if not query_terms:
            # Return first snippet if no terms
            snippet = text[:snippet_length] + "..." if len(text) > snippet_length else text
            return snippet, 0.5, "", ""
        
        sentences = re.split(r'[.!?]+', text)
        best_snippet = ""
        best_score = 0
        best_context_before = ""
        best_context_after = ""
        
        for i, sentence in enumerate(sentences):
            if not sentence.strip():
                continue
                
            sentence_lower = sentence.lower()
            
            # Calculate relevance score for this sentence
            matches = 0
            for term in query_terms:
                if term in sentence_lower:
                    matches += 1
            
            score = matches / len(query_terms) if query_terms else 0
            
            # Boost score for exact phrase matches
            if len(query_terms) > 1:
                query_phrase = " ".join(query_terms[:3])  # Use first 3 terms
                if query_phrase in sentence_lower:
                    score += 0.3
            
            if score > best_score:
                best_score = score
                
                # Create snippet with context
                snippet_sentences = [sentence.strip()]
                current_length = len(sentence)
                
                # Add sentences before and after until we reach target length
                j = 1
                while current_length < snippet_length and (i - j >= 0 or i + j < len(sentences)):
                    if i - j >= 0 and current_length < snippet_length:
                        prev_sentence = sentences[i - j].strip()
                        if prev_sentence:
                            snippet_sentences.insert(0, prev_sentence)
                            current_length += len(prev_sentence)
                    
                    if i + j < len(sentences) and current_length < snippet_length:
                        next_sentence = sentences[i + j].strip()
                        if next_sentence:
                            snippet_sentences.append(next_sentence)
                            current_length += len(next_sentence)
                    
                    j += 1
                
                best_snippet = ". ".join(snippet_sentences)
                
                # Truncate if too long
                if len(best_snippet) > snippet_length:
                    best_snippet = best_snippet[:snippet_length] + "..."
                
                # Get context
                context_start = max(0, i - 2)
                context_end = min(len(sentences), i + 3)
                
                if context_start < i:
                    best_context_before = ". ".join(sentences[context_start:i]).strip()
                if i + 1 < context_end:
                    best_context_after = ". ".join(sentences[i + 1:context_end]).strip()
        
        # Fallback if no good matches found
        if not best_snippet:
            best_snippet = text[:snippet_length] + "..." if len(text) > snippet_length else text
            best_score = 0.1
        
        return best_snippet, best_score, best_context_before, best_context_after
    
    def get_source_highlights(self, query: str, source_text: str) -> List[Dict[str, Any]]:
        """Get highlighted terms in source text"""
        query_terms = self._extract_query_terms(query)
        highlights = []
        
        text_lower = source_text.lower()
        
        for term in query_terms:
            for match in re.finditer(re.escape(term), text_lower):
                start, end = match.span()
                highlights.append({
                    "start": start,
                    "end": end,
                    "term": term,
                    "context": source_text[max(0, start-20):end+20]
                })
        
        return highlights

# Global citations service
citations_service = CitationsService()

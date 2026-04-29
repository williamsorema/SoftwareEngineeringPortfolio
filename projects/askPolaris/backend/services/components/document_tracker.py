"""
Document tracking service for extracting and tracking document references in conversations.
"""
import asyncio
import logging
from typing import Dict, List, Optional
import dspy
import re

from ..dspy_components.modules import ContextAnalyzer as DSPyContextAnalyzer


logger = logging.getLogger(__name__)


class DocumentTrackerService:
    """Service for tracking document references in conversation history."""
    
    def __init__(self, llm: dspy.LM):
        self.llm = llm
        self.context_analyzer = DSPyContextAnalyzer()
    
    async def get_previous_documents(self, conversation_history: List[Dict]) -> List[str]:
        """
        Extract previously referenced documents.
        
        Args:
            conversation_history: List of conversation messages
            
        Returns:
            List of document names
        """
        try:
            # Simple document extraction when LM is not available
            if not hasattr(dspy.settings, 'lm') or dspy.settings.lm is None:
                logger.debug("No LM configured, using simple document extraction")
                return self._extract_documents_from_conversation(conversation_history)
            
            with dspy.context(lm=self.llm):
                docs = await asyncio.to_thread(
                    self.context_analyzer.get_previous_documents,
                    conversation_history
                )
            return docs
            
        except Exception as e:
            logger.error(f"Error extracting previous documents: {e}")
            return self._extract_documents_from_conversation(conversation_history)
    
    def _extract_documents_from_conversation(self, conversation_history: List[Dict]) -> List[str]:
        """
        Extract document references from conversation history using pattern matching.
        """
        try:
            # Look for document references in assistant messages
            docs = []
            for msg in conversation_history[-5:]:  # Last 5 messages
                if msg.get("role") == "assistant":
                    content = msg.get("content", "")
                    
                    # Extract document references using multiple patterns
                    extracted_docs = self._extract_document_patterns(content)
                    docs.extend(extracted_docs)
            
            # Remove duplicates and return
            unique_docs = list(set(docs))
            logger.debug(f"Extracted documents using fallback: {unique_docs}")
            return unique_docs[:3]  # Return up to 3 documents
            
        except Exception as e:
            logger.error(f"Error in document extraction: {e}")
            return []
    
    def _extract_document_patterns(self, content: str) -> List[str]:
        """
        Extract document names from content using various patterns.
        """
        try:
            docs = []
            
            # Pattern 1: Look for text in quotes that ends with .pdf
            pdf_pattern = r'"([^"]*\.pdf[^"]*)"'
            matches = re.findall(pdf_pattern, content)
            docs.extend(matches)
            
            # Pattern 2: Look for text after "documentation" that ends with .pdf
            doc_pattern = r'documentation[^"]*"([^"]*\.pdf[^"]*)"'
            matches = re.findall(doc_pattern, content)
            docs.extend(matches)
            
            # Pattern 3: Look for text after "provided documentation" that ends with .pdf
            provided_pattern = r'provided documentation[^"]*"([^"]*\.pdf[^"]*)"'
            matches = re.findall(provided_pattern, content)
            docs.extend(matches)
            
            # Pattern 4: Look for document titles in square brackets
            bracket_pattern = r'\[([^\]]*(?:\.pdf|\.doc|\.docx|guide|manual|handbook)[^\]]*)\]'
            matches = re.findall(bracket_pattern, content, re.IGNORECASE)
            docs.extend(matches)
            
            # Pattern 5: Look for "according to" or "based on" followed by document names
            according_pattern = r'(?:according to|based on)[^"]*"([^"]*(?:\.pdf|\.doc|guide|manual)[^"]*)"'
            matches = re.findall(according_pattern, content, re.IGNORECASE)
            docs.extend(matches)
            
            return docs
            
        except Exception as e:
            logger.error(f"Error extracting document patterns: {e}")
            return []


def create_document_tracker(llm: dspy.LM) -> DocumentTrackerService:
    """Factory function for creating document tracker."""
    return DocumentTrackerService(llm)
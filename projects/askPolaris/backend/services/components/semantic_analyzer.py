"""
Semantic analysis utilities for text analysis and context detection.
"""
import asyncio
import logging
from typing import Dict, List, Optional
import dspy
import re

from ..dspy_components.modules import ContextAnalyzer as DSPyContextAnalyzer


logger = logging.getLogger(__name__)


class SemanticAnalyzerService:
    """Service for semantic analysis of text and context detection."""
    
    def __init__(self, llm: dspy.LM):
        self.llm = llm
        self.context_analyzer = DSPyContextAnalyzer()
    
    async def is_context_dependent(self, question: str) -> bool:
        """
        Check if the question needs context from previous conversation.
        
        Args:
            question: The user's question
            
        Returns:
            True if context-dependent, False otherwise
        """
        try:
            # Semantic analysis when LM is not available
            if not hasattr(dspy.settings, 'lm') or dspy.settings.lm is None:
                logger.debug("No LM configured, using semantic context dependency analysis")
                return await self._analyze_context_dependency_semantic(question)
            
            with dspy.context(lm=self.llm):
                is_dependent = await asyncio.to_thread(
                    self.context_analyzer.is_context_dependent,
                    question
                )
            return is_dependent
            
        except Exception as e:
            logger.error(f"Error checking context dependency: {e}")
            return False
    
    async def _analyze_context_dependency_semantic(self, question: str) -> bool:
        """
        Analyze if a question is context-dependent using pure structural analysis.
        No word patterns - truly scalable approach.
        """
        try:
            # The fundamental insight: ANY question in a conversation could be context-dependent
            # The only reliable way to determine this is through conversation structure
            
            # Rule 1: Length-based structural analysis
            # Very short inputs are almost always context-dependent
            word_count = len(question.split())
            if word_count <= 2:
                logger.debug(f"Very short input ({word_count} words) - likely context-dependent")
                return True
            
            # Rule 2: Grammatical completeness analysis
            # Check if this forms a complete grammatical unit
            is_complete_sentence = self._is_complete_sentence(question)
            if not is_complete_sentence:
                logger.debug(f"Incomplete sentence structure - likely context-dependent")
                return True
            
            # Rule 3: Self-containment test
            # If someone read this question without context, would they understand what's being asked?
            # We can approximate this by checking if the question contains sufficient semantic content
            semantic_density = self._calculate_semantic_density(question)
            if semantic_density < 0.3:  # Less than 30% meaningful content
                logger.debug(f"Low semantic density ({semantic_density:.2f}) - likely context-dependent")
                return True
            
            # Rule 4: Default to context-dependent in conversations
            # In a conversational context, it's safer to assume context dependency
            # This handles edge cases and ensures continuity
            logger.debug(f"Defaulting to context-dependent for conversational safety")
            return True
            
        except Exception as e:
            logger.error(f"Error in structural context dependency analysis: {e}")
            return True  # Default to context-dependent for safety

    def _is_complete_sentence(self, text: str) -> bool:
        """
        Check if text forms a complete grammatical sentence using structural cues.
        No word patterns - uses punctuation and structure only.
        """
        try:
            text = text.strip()
            
            # Empty or very short text is incomplete
            if len(text) < 3:
                return False
            
            # Check for sentence-ending punctuation
            if text.endswith(('.', '?', '!')):
                return True
            
            # Check for reasonable length (complete sentences are usually longer)
            if len(text.split()) < 3:
                return False
            
            # If it's longer and doesn't end with punctuation, it might still be complete
            # Check if it has reasonable structure (subject-verb-object approximation)
            # This is a very rough heuristic based on length and structure
            if len(text.split()) >= 4:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking sentence completeness: {e}")
            return False

    def _calculate_semantic_density(self, text: str) -> float:
        """
        Calculate semantic density - how much meaningful content vs filler words.
        Uses structural analysis without word patterns.
        """
        try:
            words = text.split()
            if not words:
                return 0.0
            
            # Count function words (articles, prepositions, etc.) vs content words
            # We approximate this by looking at word length and position
            
            # Very short words (1-2 letters) are often function words
            # Longer words are more likely to be content words
            content_word_count = 0
            
            for word in words:
                # Remove punctuation for analysis
                clean_word = ''.join(c for c in word.lower() if c.isalnum())
                
                # Heuristic: longer words are more likely to be content words
                if len(clean_word) >= 3:
                    content_word_count += 1
                elif len(clean_word) == 2:
                    # 2-letter words get partial credit
                    content_word_count += 0.5
            
            # Calculate density
            density = content_word_count / len(words)
            return density
            
        except Exception as e:
            logger.error(f"Error calculating semantic density: {e}")
            return 0.0


def create_semantic_analyzer(llm: dspy.LM) -> SemanticAnalyzerService:
    """Factory function for creating semantic analyzer."""
    return SemanticAnalyzerService(llm)
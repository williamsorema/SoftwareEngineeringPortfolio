"""
Query enhancement service for building enhanced search queries from conversation context.
"""
import asyncio
import logging
from typing import Dict, List, Optional
import dspy

from ..dspy_components.modules import ContextAnalyzer as DSPyContextAnalyzer


logger = logging.getLogger(__name__)


class QueryEnhancerService:
    """Service for enhancing queries with conversation context."""
    
    def __init__(self, llm: dspy.LM):
        self.llm = llm
        self.context_analyzer = DSPyContextAnalyzer()
    
    async def build_enhanced_query(self, key_topics: List[str], 
                                  conversation_history: List[Dict], 
                                  current_question: str) -> Optional[str]:
        """
        Build an enhanced search query using context.
        
        Args:
            key_topics: Key topics from conversation
            conversation_history: Full conversation history
            current_question: Current user question
            
        Returns:
            Enhanced search query or None
        """
        try:
            if not key_topics:
                return None
            
            # Build original context string
            topics_str = " ".join(key_topics)
            
            # Get the first user question for additional context  
            first_user_question = ""
            for msg in conversation_history:
                if msg.get("role") == "user":
                    first_user_question = msg.get("content", "")
                    break
            
            original_context = f"{first_user_question} {topics_str}".strip()
            
            # Try DSPy first, then fallback to simple combination
            if hasattr(dspy.settings, 'lm') and dspy.settings.lm is not None:
                try:
                    with dspy.context(lm=self.llm):
                        enhanced_query = await asyncio.to_thread(
                            self.context_analyzer.build_enhanced_query,
                            original_context, current_question
                        )
                    
                    logger.info(f"Enhanced query built with DSPy: '{enhanced_query[:150]}...'")
                    return enhanced_query
                except Exception as e:
                    logger.warning(f"DSPy enhanced query failed: {e}")
            
            # Improved fallback: use conversation history directly
            enhanced_query = await self._build_enhanced_query_from_conversation(
                conversation_history, current_question
            )
            logger.info(f"Enhanced query built with conversation analysis: '{enhanced_query[:150]}...'")
            return enhanced_query
            
        except Exception as e:
            logger.error(f"Error building enhanced query: {e}")
            return None
    
    async def _build_enhanced_query_from_conversation(self, conversation_history: List[Dict], current_question: str) -> str:
        """
        Build an enhanced query using the simplest, most robust approach.
        Always combines conversation history - no patterns needed.
        """
        try:
            # Get the original user question that started the conversation
            original_question = ""
            for msg in conversation_history:
                if msg.get("role") == "user":
                    original_question = msg.get("content", "")
                    break
            
            if not original_question:
                return current_question
            
            # The simplest, most robust approach: always combine
            # This works for ALL conversation types without any pattern matching
            enhanced_query = f"{original_question} {current_question}".strip()
            
            logger.info(f"Enhanced query: '{original_question}' + '{current_question}' = '{enhanced_query}'")
            return enhanced_query
            
        except Exception as e:
            logger.error(f"Error building enhanced query from conversation: {e}")
            return current_question


def create_query_enhancer(llm: dspy.LM) -> QueryEnhancerService:
    """Factory function for creating query enhancer."""
    return QueryEnhancerService(llm)
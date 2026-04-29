"""
Async context analyzer service - main orchestrator for context analysis.
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any
import dspy

from ..interfaces.base import IContextAnalyzer, ContextAnalysis, ConversationContext
from ..dspy_components.modules import ContextAnalyzer as DSPyContextAnalyzer
from ..core.dependency_container import get_container

from .semantic_analyzer import create_semantic_analyzer
from .topic_extractor import create_topic_extractor
from .document_tracker import create_document_tracker
from .query_enhancer import create_query_enhancer
from .result_booster import create_result_booster


logger = logging.getLogger(__name__)


class ContextAnalyzerService(IContextAnalyzer):
    """Main orchestrator service for analyzing conversation context and building enhanced queries."""
    
    def __init__(self, llm: dspy.LM):
        self.llm = llm
        self.context_analyzer = DSPyContextAnalyzer()
        
        # Initialize specialized services
        self.semantic_analyzer = create_semantic_analyzer(llm)
        self.topic_extractor = create_topic_extractor(llm)
        self.document_tracker = create_document_tracker(llm)
        self.query_enhancer = create_query_enhancer(llm)
        self.result_booster = create_result_booster()
    
    async def analyze_context(self, question: str, context: ConversationContext) -> ContextAnalysis:
        """
        Analyze conversation context and build enhanced search queries.
        Uses truly scalable, pattern-free approach.
        
        Args:
            question: The current question
            context: Conversation context
            
        Returns:
            ContextAnalysis with dependency info and enhanced query
        """
        try:
            # Fundamental insight: If there's conversation history, always treat as context-dependent
            # This is the most robust, scalable approach
            if not context.conversation_history:
                return ContextAnalysis(
                    is_context_dependent=False,
                    key_topics=[],
                    previous_documents=[],
                    enhanced_query=None
                )
            
            # In a conversation, always extract context and build enhanced query
            # This avoids all pattern-matching issues
            logger.info("Conversation history exists - treating as context-dependent")
            
            # Extract previous documents (this is reliable and pattern-free)
            previous_docs_task = self.document_tracker.get_previous_documents(context.conversation_history)
            
            # Build enhanced query directly from conversation history
            enhanced_query_task = self.query_enhancer._build_enhanced_query_from_conversation(
                context.conversation_history, question
            )
            
            previous_docs, enhanced_query = await asyncio.gather(
                previous_docs_task,
                enhanced_query_task
            )
            
            # Extract key topics from the enhanced query itself (simple and reliable)
            key_topics = self.topic_extractor.extract_key_topics_from_enhanced_query(enhanced_query)
            
            return ContextAnalysis(
                is_context_dependent=True,
                key_topics=key_topics,
                previous_documents=previous_docs,
                enhanced_query=enhanced_query
            )
            
        except Exception as e:
            logger.error(f"Error analyzing context: {e}")
            return ContextAnalysis(
                is_context_dependent=False,
                key_topics=[],
                previous_documents=[],
                enhanced_query=None
            )
    
    async def extract_key_topics(self, conversation_history: List[Dict]) -> List[str]:
        """
        Extract key topics from conversation history using semantic analysis.
        Delegates to TopicExtractorService.
        """
        return await self.topic_extractor.extract_key_topics(conversation_history)
    
    async def get_previous_documents(self, conversation_history: List[Dict]) -> List[str]:
        """
        Extract previously referenced documents.
        Delegates to DocumentTrackerService.
        """
        return await self.document_tracker.get_previous_documents(conversation_history)
    
    async def _is_context_dependent(self, question: str) -> bool:
        """
        Check if the question needs context from previous conversation.
        Delegates to SemanticAnalyzerService.
        """
        return await self.semantic_analyzer.is_context_dependent(question)
    
    async def _build_enhanced_query(self, key_topics: List[str], 
                                  conversation_history: List[Dict], 
                                  current_question: str) -> Optional[str]:
        """
        Build an enhanced search query using context.
        Delegates to QueryEnhancerService.
        """
        return await self.query_enhancer.build_enhanced_query(key_topics, conversation_history, current_question)
    
    def boost_search_results_with_previous_docs(self, results: Dict, 
                                              previous_docs: List[str], 
                                              question: str = "") -> Dict:
        """
        Boost search results that match previously used documents.
        Delegates to ResultBoosterService.
        """
        return self.result_booster.boost_search_results_with_previous_docs(results, previous_docs, question)



def create_context_analyzer(llm: dspy.LM) -> IContextAnalyzer:
    """Factory function for creating context analyzer."""
    return ContextAnalyzerService(llm)
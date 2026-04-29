"""
Title generation service for automatic chat session titles.
"""
import logging
import os
import dspy
from typing import Optional

from .interfaces.base import ITitleGeneratorService
from .dspy_components.modules import TitleGenerator


logger = logging.getLogger(__name__)


class TitleGeneratorService(ITitleGeneratorService):
    """Service for generating chat session titles using DSPy."""
    
    def __init__(self, llm: Optional[dspy.LM] = None):
        """
        Initialize the title generator service.
        
        Args:
            llm: DSPy language model instance. If None, uses current dspy context.
        """
        self.llm = llm
        self.title_module = TitleGenerator()
        self.enabled = os.getenv("ENABLE_AUTO_TITLES", "true").lower() == "true"
        
    def generate_title(self, user_question: str, ai_response: str) -> str:
        """
        Generate a concise title for a chat conversation.
        
        Args:
            user_question: The user's initial question
            ai_response: The AI's response
            
        Returns:
            A concise title for the conversation, or None if generation fails
        """
        if not self.enabled:
            logger.debug("Auto title generation is disabled")
            return None
            
        if not user_question or not ai_response:
            logger.warning("Missing user question or AI response for title generation")
            return None
            
        try:
            # Truncate inputs if they're too long to avoid token limits
            user_question_truncated = user_question[:500] if len(user_question) > 500 else user_question
            ai_response_truncated = ai_response[:500] if len(ai_response) > 500 else ai_response
            
            logger.debug(f"Generating title for conversation")
            
            # Use DSPy context if LM was provided
            if self.llm:
                with dspy.context(lm=self.llm):
                    title = self.title_module.forward(
                        user_question=user_question_truncated,
                        ai_response=ai_response_truncated
                    )
            else:
                # Use current DSPy context
                title = self.title_module.forward(
                    user_question=user_question_truncated,
                    ai_response=ai_response_truncated
                )
            
            # Clean up the title
            title = title.strip()
            if title and len(title) > 100:
                title = title[:100].strip()
                
            logger.info(f"Generated title: '{title}'")
            return title
            
        except Exception as e:
            logger.error(f"Error generating title: {e}")
            return None


def create_title_generator_service(llm: Optional[dspy.LM] = None) -> ITitleGeneratorService:
    """Factory function for creating title generator service."""
    return TitleGeneratorService(llm)
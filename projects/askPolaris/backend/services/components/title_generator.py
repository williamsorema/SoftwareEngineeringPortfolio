"""
Service for automatic conversation title generation using DSPy components.
"""
import logging
import os
from typing import Optional
from services.interfaces.base import ITitleGeneratorService
from services.dspy_components.modules import TitleGenerator

logger = logging.getLogger(__name__)


class TitleGeneratorService(ITitleGeneratorService):
    """
    Service for generating concise, descriptive titles for chat conversations.
    
    Uses DSPy components to generate titles based on the first meaningful
    exchange between user and AI.
    """
    
    def __init__(self):
        """Initialize the title generator service."""
        self.title_generator = TitleGenerator()
        self.auto_generation_enabled = self._get_auto_generation_setting()
        
    def _get_auto_generation_setting(self) -> bool:
        """Check if automatic title generation is enabled via environment variable."""
        return os.getenv('AUTO_GENERATE_TITLES', 'true').lower() in ('true', '1', 'yes', 'on')
    
    async def generate_title(self, user_question: str, ai_response: str) -> str:
        """
        Generate a title for a conversation based on the first exchange.
        
        Args:
            user_question: The user's first meaningful question
            ai_response: The AI's response to understand context
            
        Returns:
            Generated conversation title or "New Chat" if generation fails
        """
        try:
            logger.debug(f"Generating title for question: {user_question[:50]}...")
            
            # Clean and validate inputs
            if not user_question or not user_question.strip():
                logger.warning("Empty user question provided for title generation")
                return "New Chat"
            
            user_question = user_question.strip()
            ai_response = ai_response.strip() if ai_response else ""
            
            # Use the DSPy module to generate the title
            title = self.title_generator.generate_from_conversation(
                first_user_message=user_question,
                first_ai_response=ai_response
            )
            
            # Additional validation and cleanup
            title = self._clean_title(title)
            
            logger.info(f"Generated title: '{title}' for question: {user_question[:30]}...")
            return title
            
        except Exception as e:
            logger.error(f"Failed to generate title: {e}")
            logger.debug(f"Title generation error details", exc_info=True)
            return "New Chat"
    
    async def should_generate_title(self, session_id: str, current_title: Optional[str]) -> bool:
        """
        Determine if a title should be automatically generated.
        
        Args:
            session_id: The session ID
            current_title: The current title of the session
            
        Returns:
            True if title should be generated, False otherwise
        """
        try:
            # Check if auto-generation is globally enabled
            if not self.auto_generation_enabled:
                logger.debug(f"Auto-generation disabled globally for session {session_id}")
                return False
            
            # Don't overwrite user-set titles (anything other than "New Chat" or None)
            if current_title and current_title.strip() and current_title.strip() != "New Chat":
                logger.debug(f"Session {session_id} already has custom title: '{current_title}'")
                return False
            
            # Generate title for new chats or those with default title
            return True
            
        except Exception as e:
            logger.error(f"Error checking if title should be generated: {e}")
            return False
    
    def _clean_title(self, title: str) -> str:
        """
        Clean and validate the generated title.
        
        Args:
            title: Raw title from DSPy generation
            
        Returns:
            Cleaned title
        """
        if not title or not title.strip():
            return "New Chat"
        
        title = title.strip()
        
        # Remove surrounding quotes if present
        if (title.startswith('"') and title.endswith('"')) or \
           (title.startswith("'") and title.endswith("'")):
            title = title[1:-1].strip()
        
        # Remove common prefixes that might be generated
        prefixes_to_remove = [
            "Title: ", "Chat: ", "Conversation: ", "Topic: ",
            "Help with ", "How to ", "Question about "
        ]
        
        for prefix in prefixes_to_remove:
            if title.lower().startswith(prefix.lower()):
                title = title[len(prefix):].strip()
        
        # Ensure first letter is capitalized
        if title:
            title = title[0].upper() + title[1:]
        
        # Limit length to reasonable bounds
        if len(title) > 60:
            title = title[:57] + "..."
        
        # Ensure minimum length
        if len(title) < 3:
            return "New Chat"
        
        return title
    
    def set_auto_generation_enabled(self, enabled: bool) -> None:
        """
        Enable or disable automatic title generation.
        
        Args:
            enabled: Whether to enable auto-generation
        """
        self.auto_generation_enabled = enabled
        logger.info(f"Auto title generation {'enabled' if enabled else 'disabled'}")
    
    def is_auto_generation_enabled(self) -> bool:
        """Check if automatic title generation is currently enabled."""
        return self.auto_generation_enabled


def create_title_generator_service() -> ITitleGeneratorService:
    """Factory function to create a title generator service."""
    return TitleGeneratorService()
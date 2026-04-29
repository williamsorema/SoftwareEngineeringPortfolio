"""
Refactored AI Service using scalable architecture.
"""
import logging
import os
import time
from typing import Optional, Union, AsyncGenerator

from .interfaces.base import IConversationPipeline, ConversationContext
from .core.dependency_container import DependencyContainer
from .core.service_configuration import create_configured_container
from .rag_logger import (
    get_rag_logger, RAGLogger, ChatbotRequestMetrics, ChatbotConversationMetrics,
    create_chatbot_operation_id, hash_question
)


class AIServiceV2:
    """
    Refactored AI Service with scalable architecture.
    
    This service acts as a thin orchestration layer that delegates to
    specialized components through a conversation pipeline.
    """
    
    def __init__(self, container: Optional[DependencyContainer] = None, 
                 redis_url: Optional[str] = None):
        """
        Initialize the AI service.
        
        Args:
            container: Optional dependency container
            redis_url: Optional Redis URL for caching
        """
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler("ai_service.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger("ai_service_v2")
        
        # Ensure logs directory exists
        os.makedirs("logs", exist_ok=True)
        
        # Setup dependency container
        if container is None:
            container = create_configured_container(redis_url)
        self.container = container
        
        # Get the conversation pipeline
        self.conversation_pipeline = container.get(IConversationPipeline)
        
        # Initialize RAG logger for evaluation
        self.rag_logger = get_rag_logger()
        
        self.logger.info("AI Service V2 initialized successfully")
    
    async def ask_polaris(
        self,
        question: str,
        persona: str = None,
        conversation_history = None,
        user_id: str = None,
        learning_style: str = None,
        session_id: str = None,
        immediate_file_content: dict = None,
        wizard_context: dict = None,
        mock: bool = False,
        stream: bool = False
    ) -> Union[str, AsyncGenerator[str, None]]:
        """
        Main entry point for asking Polaris a question.
        
        Args:
            question: The user's question
            persona: User's experience level (Beginner, Intermediate, Advanced)
            conversation_history: List of previous messages
            user_id: User identifier for personalization
            learning_style: User's learning style preference
            session_id: Session identifier for state management
            immediate_file_content: Optional file content for analysis
            wizard_context: Dict containing wizard selections (intent, category, type, system_prompt)
            mock: Whether to use mock responses
            stream: Whether to stream the response
            
        Returns:
            Response string or async generator for streaming
        """
        start_time = time.time()
        operation_id = create_chatbot_operation_id(session_id or "unknown")
        
        try:
            # Validate inputs
            if not question or not question.strip():
                error_msg = "Please provide a question."
                
                # Log validation error
                self.rag_logger.log_ai_service_error(
                    "input_validation",
                    "Empty question provided",
                    {
                        "question": question,
                        "stream": stream,
                        "mock": mock,
                        "has_immediate_file": immediate_file_content is not None
                    },
                    session_id or "unknown",
                    user_id or "unknown",
                    operation_id
                )
                
                if stream:
                    async def error_stream():
                        yield error_msg
                    return error_stream()
                else:
                    return error_msg
            
            # Extract wizard context fields for logging
            wizard_context_extraction_start = time.time()
            wizard_fields = {}
            if hasattr(session_id, 'wizard_help_needed'):
                wizard_fields['help_needed'] = getattr(session_id, 'wizard_help_needed', None)
            if hasattr(session_id, 'wizard_stage'):
                wizard_fields['stage'] = getattr(session_id, 'wizard_stage', None)
            if hasattr(session_id, 'wizard_issue_type'):
                wizard_fields['issue_type'] = getattr(session_id, 'wizard_issue_type', None)
            if hasattr(session_id, 'wizard_issue_context'):
                wizard_fields['issue_context'] = getattr(session_id, 'wizard_issue_context', None)
            if hasattr(session_id, 'wizard_device'):
                wizard_fields['device'] = getattr(session_id, 'wizard_device', None)
            if hasattr(session_id, 'wizard_software'):
                wizard_fields['software'] = getattr(session_id, 'wizard_software', None)
            wizard_context_extraction_time = (time.time() - wizard_context_extraction_start) * 1000

            # Extract wizard context data
            wizard_help_needed = None
            wizard_stage = None
            wizard_issue_type = None
            wizard_issue_context = None
            wizard_device = None
            wizard_software = None
            wizard_system_prompt = None
            
            if wizard_context:
                self.logger.info(f"Wizard context received: {wizard_context}")
                wizard_help_needed = wizard_context.get("HelpNeeded")
                wizard_stage = wizard_context.get("stage")
                wizard_issue_type = wizard_context.get("IssueType")
                wizard_issue_context = wizard_context.get("IssueContext")
                wizard_device = wizard_context.get("device")
                wizard_software = wizard_context.get("Software")
                wizard_system_prompt = wizard_context.get("systemPrompt")
                self.logger.info(f"Extracted wizard_device: {wizard_device}")
            
            # Setup conversation context
            context_building_start = time.time()
            context = ConversationContext(
                session_id=session_id,
                user_id=user_id,
                conversation_history=conversation_history or [],
                current_state=None,  # Will be set by pipeline
                persona=persona,
                learning_style=learning_style,
                wizard_help_needed=wizard_help_needed,
                wizard_stage=wizard_stage,
                wizard_issue_type=wizard_issue_type,
                wizard_issue_context=wizard_issue_context,
                wizard_device=wizard_device,
                wizard_software=wizard_software,
                wizard_system_prompt=wizard_system_prompt
            )
            context_building_time = (time.time() - context_building_start) * 1000
            
            # Log comprehensive request metrics
            request_metrics = ChatbotRequestMetrics(
                endpoint="ai_service_v2.ask_polaris",
                user_id=user_id or "unknown",
                session_id=session_id or "unknown",
                question_hash=hash_question(question),
                has_file_upload=immediate_file_content is not None,
                file_content_length=len(str(immediate_file_content)) if immediate_file_content else 0,
                file_type=immediate_file_content.get('type') if immediate_file_content else None,
                stream_mode=stream,
                mock_mode=mock,
                persona=persona,
                learning_style=learning_style,
                conversation_history_length=len(conversation_history) if conversation_history else 0
            )
            
            self.rag_logger.log_chatbot_request(request_metrics)
            
            self.logger.info(f"Processing question: '{question[:100]}...' "
                           f"(User: {user_id}, Session: {session_id}, Stream: {stream})")
            
            # Process through the conversation pipeline with timing
            pipeline_start = time.time()
            result = await self.conversation_pipeline.process_question(
                question=question,
                context=context,
                immediate_file_content=immediate_file_content,
                mock=mock,
                stream=stream
            )
            pipeline_time = (time.time() - pipeline_start) * 1000
            
            total_time = (time.time() - start_time) * 1000
            
            # Log comprehensive conversation metrics
            # Note: response_metrics will be populated by response generator
            # We'll just log the AI service metrics for now
            ai_service_metrics = {
                "wizard_context_extraction_time_ms": wizard_context_extraction_time,
                "context_building_time_ms": context_building_time,
                "pipeline_processing_time_ms": pipeline_time,
                "total_orchestration_time_ms": total_time,
                "wizard_fields": wizard_fields,
                "wizard_fields_count": len([v for v in wizard_fields.values() if v is not None]),
                "has_wizard_context": any(v is not None for v in wizard_fields.values())
            }
            
            # Log AI service performance separately since response metrics aren't available yet
            self.rag_logger.log_user_interaction_pattern(
                session_id=session_id or "unknown",
                user_id=user_id or "unknown",
                interaction_type="ai_service_orchestration",
                interaction_data=ai_service_metrics
            )
            
            return result
            
        except Exception as e:
            total_time = (time.time() - start_time) * 1000
            
            self.logger.error(f"Error in ask_polaris: {e}")
            error_msg = "I apologize, but I encountered an error processing your question. Please try again."
            
            # Log comprehensive error information
            self.rag_logger.log_ai_service_error(
                "ai_service_processing",
                str(e),
                {
                    "question": question,
                    "persona": persona,
                    "learning_style": learning_style,
                    "stream": stream,
                    "mock": mock,
                    "has_immediate_file": immediate_file_content is not None,
                    "conversation_history_length": len(conversation_history) if conversation_history else 0,
                    "processing_time_ms": total_time,
                    "error_type": type(e).__name__
                },
                session_id or "unknown",
                user_id or "unknown",
                operation_id
            )
            
            if stream:
                async def error_stream():
                    yield error_msg
                return error_stream()
            else:
                return error_msg
    
    def get_container(self) -> DependencyContainer:
        """Get the dependency container for advanced usage."""
        return self.container
    
    async def health_check(self) -> dict:
        """
        Perform a health check on the service.
        
        Returns:
            Health status information
        """
        try:
            # Test basic functionality
            test_result = await self.ask_polaris(
                "Hello", 
                mock=True, 
                stream=False
            )
            
            return {
                "status": "healthy",
                "test_response": test_result[:50] + "..." if len(test_result) > 50 else test_result,
                "components": {
                    "conversation_pipeline": "healthy",
                    "dependency_container": "healthy"
                }
            }
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "components": {
                    "conversation_pipeline": "error",
                    "dependency_container": "error"
                }
            }


# Factory function for backward compatibility
def create_ai_service(redis_url: Optional[str] = None) -> AIServiceV2:
    """
    Factory function to create an AI service instance.
    
    Args:
        redis_url: Optional Redis URL for caching
        
    Returns:
        Configured AI service instance
    """
    return AIServiceV2(redis_url=redis_url)


# Singleton instance for backward compatibility
_ai_service_instance = None


def get_ai_service(redis_url: Optional[str] = None) -> AIServiceV2:
    """
    Get singleton AI service instance.
    
    Args:
        redis_url: Optional Redis URL for caching
        
    Returns:
        AI service singleton instance
    """
    global _ai_service_instance
    if _ai_service_instance is None:
        _ai_service_instance = create_ai_service(redis_url)
    return _ai_service_instance
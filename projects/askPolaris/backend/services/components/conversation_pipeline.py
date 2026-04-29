"""
Conversation pipeline orchestrator.
"""
import asyncio
import logging
from typing import Optional, Any, AsyncGenerator, Union
from datetime import datetime

from ..interfaces.base import (
    IConversationPipeline, IQuestionClassifier, IContextAnalyzer,
    IResponseGenerator, ISessionManager, IUserProfileService,
    ConversationContext, ConversationState, QuestionType, ReplyType,
    GenerationRequest
)


logger = logging.getLogger(__name__)


class ConversationPipelineService(IConversationPipeline):
    """Main conversation pipeline orchestrator."""
    
    def __init__(self, 
                 question_classifier: IQuestionClassifier,
                 context_analyzer: IContextAnalyzer,
                 response_generator: IResponseGenerator,
                 session_manager: ISessionManager,
                 user_profile_service: IUserProfileService):
        self.question_classifier = question_classifier
        self.context_analyzer = context_analyzer
        self.response_generator = response_generator
        self.session_manager = session_manager
        self.user_profile_service = user_profile_service
    
    async def process_question(self, question: str, context: ConversationContext,
                             immediate_file_content: Optional[dict] = None,
                             mock: bool = False, stream: bool = False) -> Union[str, AsyncGenerator[str, None]]:
        """
        Process a question through the full conversation pipeline.
        
        Args:
            question: The user's question
            context: Conversation context
            immediate_file_content: Optional file content for analysis
            mock: Whether to use mock responses
            stream: Whether to stream the response
            
        Returns:
            Response string or async generator for streaming
        """
        try:
            session_id = context.session_id
            internal_session_id = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{hash(question)%10000:04d}"
            
            logger.info(f"Processing question [Session: {internal_session_id}]: '{question[:100]}...'")
            
            # Get current session state
            if session_id:
                current_state = await self.session_manager.get_session_state(session_id)
                context.current_state = current_state
            else:
                context.current_state = ConversationState.AWAITING_INITIAL_PROMPT
            
            # Check if this is a follow-up question based on conversation history
            # If we have conversation history, treat as follow-up regardless of session state
            if context.conversation_history and len(context.conversation_history) > 0:
                logger.info("Conversation history detected, treating as follow-up question")
                return await self._handle_follow_up_question(
                    question, context, immediate_file_content, mock, stream, internal_session_id
                )
            
            logger.info(f"Current state: {context.current_state}")
            
            # Route based on current state
            if context.current_state == ConversationState.AWAITING_INITIAL_PROMPT:
                return await self._handle_initial_prompt(
                    question, context, immediate_file_content, mock, stream, internal_session_id
                )
            elif context.current_state == ConversationState.AWAITING_CLARIFICATION:
                return await self._handle_clarification_response(
                    question, context, immediate_file_content, mock, stream, internal_session_id
                )
            else:  # CONVERSING
                return await self._handle_follow_up_question(
                    question, context, immediate_file_content, mock, stream, internal_session_id
                )
                
        except Exception as e:
            logger.error(f"Error in conversation pipeline: {e}")
            error_msg = "I apologize, but I encountered an error processing your question. Please try again."
            
            if stream:
                async def error_stream():
                    yield error_msg
                return error_stream()
            else:
                return error_msg
    
    async def _handle_initial_prompt(self, question: str, context: ConversationContext,
                                   immediate_file_content: Optional[dict], mock: bool, 
                                   stream: bool, internal_session_id: str) -> Union[str, AsyncGenerator[str, None]]:
        """Handle the first message in a conversation."""
        logger.info(f"Handling initial prompt: '{question}'")
        
        # Classify the question
        classification = await self.question_classifier.classify_question(question, context)
        
        # Handle greetings
        if classification.question_type == QuestionType.GREETING:
            response = "Hello! I am Polaris, your IT support assistant. How can I help you today?"
            logger.info("Greeting detected")
            
            if stream:
                async def greeting_stream():
                    yield response
                return greeting_stream()
            else:
                return response
        
        # Handle non-IT questions
        if classification.question_type == QuestionType.NON_IT:
            response = ("I'm your IT support assistant. I can only answer questions related to IT topics such as "
                       "computer problems, software, networks, and technical issues. Please ask me an IT-related question.")
            logger.info("Non-IT question rejected")
            
            if stream:
                async def rejection_stream():
                    yield response
                return rejection_stream()
            else:
                return response
        
        # Handle vague questions
        if classification.question_type == QuestionType.VAGUE:
            if classification.clarifying_question:
                # Update session state and return clarifying question
                if context.session_id:
                    await self.session_manager.update_session_state(
                        context.session_id, ConversationState.AWAITING_CLARIFICATION
                    )
                
                logger.info(f"Vague question detected, asking: {classification.clarifying_question}")
                
                if stream:
                    async def clarification_stream():
                        yield classification.clarifying_question
                    return clarification_stream()
                else:
                    return classification.clarifying_question
        
        # Question is clear, proceed with full answer
        logger.info("Question is clear, proceeding with full answer")
        
        # Update session state
        if context.session_id:
            await self.session_manager.update_session_state(
                context.session_id, ConversationState.CONVERSING
            )
        
        return await self._generate_full_answer(
            question, context, classification, None, immediate_file_content, mock, stream
        )
    
    async def _handle_clarification_response(self, user_reply: str, context: ConversationContext,
                                           immediate_file_content: Optional[dict], mock: bool, 
                                           stream: bool, internal_session_id: str) -> Union[str, AsyncGenerator[str, None]]:
        """Handle user's response when awaiting clarification."""
        logger.info(f"Handling clarification response: '{user_reply}'")
        
        # Get the original question from conversation history
        original_question = ""
        clarifying_question = "the clarifying question I asked"
        
        # Look for the last user message in the conversation history
        user_messages = [msg for msg in context.conversation_history if msg.get("role") == "user"]
        if user_messages:
            original_question = user_messages[-1]["content"]
        
        if not original_question:
            logger.warning("No original question found, treating as new initial prompt")
            if context.session_id:
                await self.session_manager.update_session_state(
                    context.session_id, ConversationState.AWAITING_INITIAL_PROMPT
                )
            return await self._handle_initial_prompt(
                user_reply, context, immediate_file_content, mock, stream, internal_session_id
            )
        
        # Classify the user's reply
        reply_type = await self.question_classifier.classify_reply(
            original_question, clarifying_question, user_reply
        )
        
        if reply_type == ReplyType.IS_AN_ANSWER:
            logger.info("User provided clarification, combining questions")
            # User provided the info we asked for
            combined_prompt = f"The user's problem is '{original_question}'. When asked for more details, they said '{user_reply}'."
            
            # Update session state
            if context.session_id:
                await self.session_manager.update_session_state(
                    context.session_id, ConversationState.CONVERSING
                )
            
            # Generate full answer with combined prompt
            return await self._generate_full_answer(
                combined_prompt, context, None, None, immediate_file_content, mock, stream
            )
        
        elif reply_type == ReplyType.IS_A_NEW_QUESTION:
            logger.info("User asked new question, pivoting conversation")
            # User asked a new question, pivot the conversation
            if context.session_id:
                await self.session_manager.update_session_state(
                    context.session_id, ConversationState.AWAITING_INITIAL_PROMPT
                )
            return await self._handle_initial_prompt(
                user_reply, context, immediate_file_content, mock, stream, internal_session_id
            )
        
        else:  # IS_UNRELATED_STATEMENT
            logger.info("Unrelated statement, guiding user back")
            response = "I'm sorry, I didn't quite understand. To help with your original problem, could you please provide the information I asked for?"
            
            if stream:
                async def unrelated_stream():
                    yield response
                return unrelated_stream()
            else:
                return response
    
    async def _handle_follow_up_question(self, question: str, context: ConversationContext,
                                       immediate_file_content: Optional[dict], mock: bool, 
                                       stream: bool, internal_session_id: str) -> Union[str, AsyncGenerator[str, None]]:
        """Handle follow-up questions in an ongoing conversation."""
        logger.info(f"Handling follow-up question: '{question}'")
        
        # Analyze context for this follow-up question
        context_analysis = await self.context_analyzer.analyze_context(question, context)
        
        logger.info(f"Context analysis: dependent={context_analysis.is_context_dependent}, "
                   f"topics={len(context_analysis.key_topics)}, "
                   f"docs={len(context_analysis.previous_documents)}")
        
        # Generate response with context analysis
        return await self._generate_full_answer(
            question, context, None, context_analysis, immediate_file_content, mock, stream
        )
    
    async def _generate_full_answer(self, question: str, context: ConversationContext,
                                  classification: Optional[Any], context_analysis: Optional[Any],
                                  immediate_file_content: Optional[dict], mock: bool, 
                                  stream: bool) -> Union[str, AsyncGenerator[str, None]]:
        """Generate the full answer using the response generator."""
        try:
            # Create generation request
            request = GenerationRequest(
                question=question,
                context=context,
                classification=classification,
                context_analysis=context_analysis,
                immediate_file_content=immediate_file_content,
                mock=mock
            )
            
            # Generate response
            if stream:
                return self.response_generator.generate_response(request)
            else:
                response = await self.response_generator.generate_response_sync(request)
                return response.content
                
        except Exception as e:
            logger.error(f"Error generating full answer: {e}")
            error_msg = "I apologize, but I encountered an error generating a response. Please try again."
            
            if stream:
                async def error_stream():
                    yield error_msg
                return error_stream()
            else:
                return error_msg


def create_conversation_pipeline(
    question_classifier: IQuestionClassifier,
    context_analyzer: IContextAnalyzer,
    response_generator: IResponseGenerator,
    session_manager: ISessionManager,
    user_profile_service: IUserProfileService
) -> IConversationPipeline:
    """Factory function for creating conversation pipeline."""
    return ConversationPipelineService(
        question_classifier,
        context_analyzer,
        response_generator,
        session_manager,
        user_profile_service
    )
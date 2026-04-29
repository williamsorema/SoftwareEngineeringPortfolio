"""
Async response generator service.
"""
import asyncio
import logging
import time
from typing import Dict, List, Optional, Any, AsyncGenerator
import dspy

from ..interfaces.base import (
    IResponseGenerator, IUserProfileService, GenerationRequest, 
    GenerationResponse, ConversationContext, IContextAnalyzer
)
from ..dspy_components.modules import RAGAwareClarificationModule
from .context_builder import ContextBuilderService
from clients.azure_openai import AzureOpenAIClient
from clients.azure_search import AzureSearchClient
from services.rag_service import RAGService
from services.rag_logger import (
    get_rag_logger, RAGLogger, ChatbotResponseMetrics, 
    create_chatbot_operation_id, hash_question
)


logger = logging.getLogger(__name__)


class ResponseGeneratorService(IResponseGenerator):
    """Service for generating responses using RAG and LLM."""
    
    def __init__(self, azure_client: AzureOpenAIClient, search_client: AzureSearchClient, 
                 llm: dspy.LM, user_profile_service: IUserProfileService, 
                 context_analyzer: IContextAnalyzer):
        self.azure_client = azure_client
        self.search_client = search_client
        self.llm = llm
        self.user_profile_service = user_profile_service
        self.context_analyzer = context_analyzer
        self.clarification_module = RAGAwareClarificationModule()
        self.rag_service = RAGService()
        self.rag_logger = get_rag_logger()

        self.context_builder = ContextBuilderService()
    
    async def generate_response(self, request: GenerationRequest) -> AsyncGenerator[str, None]:
        """
        Generate a streaming response.
        
        Args:
            request: Generation request with all context
            
        Yields:
            Response chunks
        """
        start_time = time.time()
        operation_id = create_chatbot_operation_id(request.context.session_id or "unknown")
        
        # Initialize timing metrics
        rag_context_time = 0.0
        system_content_time = 0.0
        message_building_time = 0.0
        ai_generation_time = 0.0
        followup_generation_time = 0.0
        
        try:
            # Get RAG context with timing
            rag_start = time.time()
            rag_results = await self._get_rag_context(request)
            rag_context_time = (time.time() - rag_start) * 1000
            
            # Build system message with timing
            system_start = time.time()
            system_content = await self._build_system_content(request, rag_results)
            system_content_time = (time.time() - system_start) * 1000
            
            # Build messages with timing
            messages_start = time.time()
            messages = await self._build_messages(request, system_content, rag_results)
            message_building_time = (time.time() - messages_start) * 1000
            
            # Generate streaming response with timing
            temperature = self._get_temperature(request.context.persona, rag_results['using_rag'])
            temperature_reasoning = f"Persona: {request.context.persona}, Using RAG: {rag_results['using_rag']}"
            
            logger.info(f"Generating streaming response with temperature {temperature}")
            
            ai_start = time.time()
            response = self.azure_client.generate_response(
                messages,
                temperature=temperature,
                max_tokens=800,
                token_budget=6000,
                mock=request.mock,
                stream=True
            )
            
            full_answer = ""
            async for chunk in self._make_async_generator(response):
                full_answer += chunk
                yield chunk
            
            ai_generation_time = (time.time() - ai_start) * 1000
            
            # Check for uncertainty after streaming
            has_uncertainty = self._detect_uncertainty(full_answer)
            followup_generated = False
            
            if has_uncertainty:
                logger.info("Uncertainty detected, generating follow-up")
                followup_start = time.time()
                with dspy.context(lm=self.llm):
                    followup = await asyncio.to_thread(
                        self.clarification_module.forward,
                        question=request.question,
                        has_relevant_docs=rag_results['using_rag'],
                        doc_specificity="general" if rag_results['using_rag'] else "none"
                    )
                if followup:
                    full_answer += "\n\n" + followup
                    followup_generated = True
                    yield "\n\n" + followup
                followup_generation_time = (time.time() - followup_start) * 1000
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Log comprehensive response metrics
            response_metrics = ChatbotResponseMetrics(
                response_type="streaming",
                response_length=len(full_answer),
                generation_latency_ms=processing_time,
                temperature_used=temperature,
                temperature_reasoning=temperature_reasoning,
                uncertainty_detected=has_uncertainty,
                follow_up_generated=followup_generated,
                model_used=getattr(self.azure_client, 'model_name', 'unknown'),
                token_usage={}  # Will be populated if available from azure_client
            )
            
            # Add detailed timing breakdown and search metadata
            response_metrics.rag_context_time_ms = rag_context_time
            response_metrics.system_content_time_ms = system_content_time
            response_metrics.message_building_time_ms = message_building_time
            response_metrics.ai_generation_time_ms = ai_generation_time
            response_metrics.followup_generation_time_ms = followup_generation_time
            response_metrics.search_metadata = rag_results.get('search_metadata', {})
            
            self.rag_logger.log_chatbot_response(
                response_metrics, 
                request.context.session_id or "unknown", 
                request.context.user_id or "unknown"
            )
            
            logger.info(f"Streaming response completed in {processing_time}ms")
            
        except Exception as e:
            logger.error(f"Error in streaming response generation: {e}")
            
            # Log error response metrics
            error_response_metrics = ChatbotResponseMetrics(
                response_type="error",
                response_length=0,
                generation_latency_ms=int((time.time() - start_time) * 1000),
                temperature_used=0.0,
                temperature_reasoning="error_occurred",
                uncertainty_detected=False,
                follow_up_generated=False,
                model_used="none"
            )
            
            self.rag_logger.log_chatbot_response(
                error_response_metrics,
                request.context.session_id or "unknown",
                request.context.user_id or "unknown"
            )
            
            # Log the error with context
            self.rag_logger.log_ai_service_error(
                "streaming_response_generation",
                str(e),
                {
                    "request_question": request.question,
                    "request_mock": request.mock,
                    "has_immediate_file": request.immediate_file_content is not None,
                    "persona": request.context.persona,
                    "learning_style": request.context.learning_style
                },
                request.context.session_id or "unknown",
                request.context.user_id or "unknown",
                operation_id
            )
            
            yield f"I apologize, but I encountered an error generating a response. Please try again."
    
    async def generate_response_sync(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate a non-streaming response.
        
        Args:
            request: Generation request with all context
            
        Returns:
            Complete generation response
        """
        start_time = time.time()
        operation_id = create_chatbot_operation_id(request.context.session_id or "unknown")
        
        # Initialize timing metrics
        rag_context_time = 0.0
        system_content_time = 0.0
        message_building_time = 0.0
        ai_generation_time = 0.0
        followup_generation_time = 0.0
        
        try:
            # Get RAG context with timing
            rag_start = time.time()
            rag_results = await self._get_rag_context(request)
            rag_context_time = (time.time() - rag_start) * 1000
            
            # Build system message with timing
            system_start = time.time()
            system_content = await self._build_system_content(request, rag_results)
            system_content_time = (time.time() - system_start) * 1000
            
            # Build messages with timing
            messages_start = time.time()
            messages = await self._build_messages(request, system_content, rag_results)
            message_building_time = (time.time() - messages_start) * 1000
            
            # Generate response with timing
            temperature = self._get_temperature(request.context.persona, rag_results['using_rag'])
            temperature_reasoning = f"Persona: {request.context.persona}, Using RAG: {rag_results['using_rag']}"
            
            logger.info(f"Generating sync response with temperature {temperature}")
            
            ai_start = time.time()
            response = self.azure_client.generate_response(
                messages,
                temperature=temperature,
                max_tokens=800,
                token_budget=6000,
                mock=request.mock,
                stream=False
            )
            ai_generation_time = (time.time() - ai_start) * 1000
            
            # Check for uncertainty
            has_uncertainty = self._detect_uncertainty(response)
            followup_generated = False
            
            if has_uncertainty:
                logger.info("Uncertainty detected, generating follow-up")
                followup_start = time.time()
                with dspy.context(lm=self.llm):
                    followup = await asyncio.to_thread(
                        self.clarification_module.forward,
                        question=request.question,
                        has_relevant_docs=rag_results['using_rag'],
                        doc_specificity="general" if rag_results['using_rag'] else "none"
                    )
                if followup:
                    response += "\n\n" + followup
                    followup_generated = True
                followup_generation_time = (time.time() - followup_start) * 1000
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Log comprehensive response metrics
            response_metrics = ChatbotResponseMetrics(
                response_type="sync",
                response_length=len(response),
                generation_latency_ms=processing_time,
                temperature_used=temperature,
                temperature_reasoning=temperature_reasoning,
                uncertainty_detected=has_uncertainty,
                follow_up_generated=followup_generated,
                model_used=getattr(self.azure_client, 'model_name', 'unknown'),
                token_usage={}  # Will be populated if available from azure_client
            )
            
            # Add detailed timing breakdown and search metadata
            response_metrics.rag_context_time_ms = rag_context_time
            response_metrics.system_content_time_ms = system_content_time
            response_metrics.message_building_time_ms = message_building_time
            response_metrics.ai_generation_time_ms = ai_generation_time
            response_metrics.followup_generation_time_ms = followup_generation_time
            response_metrics.search_metadata = rag_results.get('search_metadata', {})
            
            self.rag_logger.log_chatbot_response(
                response_metrics, 
                request.context.session_id or "unknown", 
                request.context.user_id or "unknown"
            )
            
            return GenerationResponse(
                content=response,
                has_uncertainty=has_uncertainty,
                processing_time_ms=processing_time,
                used_rag=rag_results['using_rag'],
                sources=rag_results.get('docs', [])
            )
            
        except Exception as e:
            logger.error(f"Error in sync response generation: {e}")
            
            # Log error response metrics
            error_response_metrics = ChatbotResponseMetrics(
                response_type="error",
                response_length=0,
                generation_latency_ms=int((time.time() - start_time) * 1000),
                temperature_used=0.0,
                temperature_reasoning="error_occurred",
                uncertainty_detected=False,
                follow_up_generated=False,
                model_used="none"
            )
            
            self.rag_logger.log_chatbot_response(
                error_response_metrics,
                request.context.session_id or "unknown",
                request.context.user_id or "unknown"
            )
            
            # Log the error with context
            self.rag_logger.log_ai_service_error(
                "sync_response_generation",
                str(e),
                {
                    "request_question": request.question,
                    "request_mock": request.mock,
                    "has_immediate_file": request.immediate_file_content is not None,
                    "persona": request.context.persona,
                    "learning_style": request.context.learning_style
                },
                request.context.session_id or "unknown",
                request.context.user_id or "unknown",
                operation_id
            )
            
            return GenerationResponse(
                content="I apologize, but I encountered an error generating a response. Please try again.",
                has_uncertainty=False,
                processing_time_ms=int((time.time() - start_time) * 1000),
                used_rag=False,
                sources=[]
            )
    
    async def _get_rag_context(self, request: GenerationRequest) -> Dict:
        """Get RAG context for the request."""
        try:
            # Determine search query
            search_query = request.question
            query_enhanced = False
            if (request.context_analysis and 
                request.context_analysis.enhanced_query):
                search_query = request.context_analysis.enhanced_query
                query_enhanced = True
            
            # Perform search
            if request.context.session_id:
                results = self.search_client.search_combined(
                    search_query, 
                    session_id=request.context.session_id
                )
            else:
                results = self.search_client.search_semantic(search_query)
            
            # Boost results with previous documents if available
            had_previous_docs = False
            if (request.context_analysis and 
                request.context_analysis.previous_documents):
                
                results = self.context_analyzer.boost_search_results_with_previous_docs(
                    results, 
                    request.context_analysis.previous_documents, 
                    request.question
                )
                had_previous_docs = True
            
            # Add immediate file content if provided
            had_immediate_file = False
            if request.immediate_file_content:
                results = self.rag_service.add_immediate_file_to_results(
                    results, request.immediate_file_content
                )
                had_immediate_file = True
            
            # Determine if this is a follow-up question
            is_followup = False
            followup_detection_method = "none"
            if request.context_analysis and request.context_analysis.is_context_dependent:
                is_followup = True
                followup_detection_method = "context_analysis"
            elif request.context.conversation_history and len(request.context.conversation_history) > 0:
                # Check if this looks like a follow-up question
                follow_up_patterns = [
                    "more details", "more information", "specific steps", "how to", "what are",
                    "can you", "could you", "please explain", "tell me more", "give me",
                    "show me", "help me", "assist me", "guide me", "walk me through"
                ]
                question_lower = request.question.lower()
                is_followup = any(pattern in question_lower for pattern in follow_up_patterns)
                if is_followup:
                    followup_detection_method = "pattern_matching"
            
            # Process search results with follow-up context
            using_rag, docs = self.rag_service.process_search_results(
                results, 
                request.question,
                request.context_analysis.previous_documents if request.context_analysis else None,
                is_followup,
                session_id=request.context.session_id,
                user_id=request.context.user_id
            )
            
            # Add search metadata for logging
            search_metadata = {
                'original_query': request.question,
                'enhanced_query': search_query if query_enhanced else None,
                'query_enhanced': query_enhanced,
                'is_followup': is_followup,
                'followup_detection_method': followup_detection_method,
                'had_previous_docs': had_previous_docs,
                'had_immediate_file': had_immediate_file,
                'total_results': len(results.get('combined', [])) if isinstance(results, dict) else 0,
                'using_rag': using_rag,
                'final_docs_count': len(docs) if docs else 0
            }
            
            return {
                'results': results,
                'using_rag': using_rag,
                'docs': docs,
                'search_metadata': search_metadata
            }
            
        except Exception as e:
            logger.error(f"Error getting RAG context: {e}")
            return {
                'results': {},
                'using_rag': False,
                'docs': [],
                'search_metadata': {
                    'original_query': request.question,
                    'error': str(e)
                }
            }
    
    async def _build_system_content(self, request: GenerationRequest, 
                                   rag_results: Dict) -> str:
        """Build system content for the LLM."""
        try:
            # Get persona and learning style instructions
            persona_instr = self.context_builder.build_combined_instructions(request.context)
            
            # Build base system content
            base_system_content = (
                "You are an IT support assistant specialized in helping users with technical problems. " +
                persona_instr +
                "\n\nSTRICT GUIDELINES:\n"
                "1. ONLY answer questions related to IT topics. If a question is not IT-related, politely redirect the conversation back to IT topics.\n"
                "2. If you're uncertain about any aspect of the user's question or need more information to provide an accurate answer, ALWAYS ask follow-up questions to clarify.\n"
                "3. When providing instructions, be specific and clear. Include all necessary steps in the correct order.\n"
                "4. If you don't know the answer or aren't confident, acknowledge that and ask clarifying questions rather than making up information.\n"
                "5. Stay focused on solving the user's IT problem efficiently.\n"
                "6. For complex problems, consider breaking down your response into clear steps or sections."
            )
            
            # Add user profile context if available
            if request.context.user_id:
                user_profile = await self.user_profile_service.get_user_profile(request.context.user_id)
                if user_profile:
                    conversation_analysis = await self.user_profile_service.analyze_conversation_history(
                        request.context.conversation_history
                    )
                    profile_context = await self._create_personalized_prompt(
                        user_profile, conversation_analysis, request.context.persona
                    )
                    base_system_content += f"\n\nUSER CONTEXT: {profile_context}"
            
            # Add wizard context if available
            wizard_context = self.context_builder.build_wizard_context(request.context)
            if wizard_context:
                base_system_content += f"\n\n{wizard_context}"
            
            # Add context-dependent note if applicable
            if (request.context_analysis and 
                request.context_analysis.is_context_dependent):
                base_system_content += "\n7. This appears to be a follow-up question in an ongoing conversation. Use the conversation context to understand what the user is asking about."
            
            # Build final system content with RAG
            system_content = self.rag_service.build_system_content(
                base_system_content, 
                rag_results['using_rag'], 
                rag_results['results'],
                request.question
            )
            
            return system_content
            
        except Exception as e:
            logger.error(f"Error building system content: {e}")
            return "You are an IT support assistant. Help with technical problems."
    
    async def _build_messages(self, request: GenerationRequest, 
                            system_content: str, rag_results: Dict) -> List[Dict]:
        """Build messages for LLM."""
        try:
            # Build user content
            if rag_results['using_rag']:
                # Use enhanced query if available, otherwise use original question
                question_for_prompt = request.question
                if (request.context_analysis and 
                    request.context_analysis.enhanced_query):
                    question_for_prompt = request.context_analysis.enhanced_query
                    logger.info(f"Using enhanced query for RAG prompt: '{question_for_prompt}'")
                
                user_content = self.rag_service.build_rag_prompt(
                    rag_results['results'], 
                    question_for_prompt,
                    session_id=request.context.session_id,
                    user_id=request.context.user_id
                )
            else:
                user_content = request.question
            
            # Build messages
            messages = [{"role": "system", "content": system_content}]
            
            if request.context.conversation_history:
                messages.extend(request.context.conversation_history)
            
            messages.append({"role": "user", "content": user_content})
            
            return messages
            
        except Exception as e:
            logger.error(f"Error building messages: {e}")
            return [
                {"role": "system", "content": system_content},
                {"role": "user", "content": request.question}
            ]
    
    
    def _get_temperature(self, persona: Optional[str], using_rag: bool) -> float:
        """Get temperature based on persona and RAG usage."""
        temperature_map = {
            "Beginner": 0.8,
            "Intermediate": 0.6,
            "Advanced": 0.4
        }
        temperature = temperature_map.get(persona, 0.6)
        
        # Increase temperature slightly if not using RAG
        if not using_rag:
            temperature = min(temperature + 0.1, 0.9)
        
        return temperature
    
    def _detect_uncertainty(self, response: str) -> bool:
        """Detect uncertainty in the response."""
        uncertainty_phrases = [
            "i need more information", "could you provide more details",
            "i'm not sure", "i don't have enough information",
            "can you clarify", "need to know more", "please specify",
            "additional details would help", "could you elaborate"
        ]
        return any(phrase in response.lower() for phrase in uncertainty_phrases)
    
    async def _create_personalized_prompt(self, user_profile: Dict, 
                                        conversation_analysis: Dict, 
                                        persona: Optional[str]) -> str:
        """Create personalized prompt based on user profile."""
        try:
            if not user_profile:
                return ""
            
            # Basic profile information
            profile_context = f"The user is {user_profile.get('Name', 'Unknown')}, who works as a {user_profile.get('Job_Title', 'Unknown')} at {user_profile.get('Organization', 'Unknown')}."
            
            # Add skills and experience if available
            if user_profile.get('Skills'):
                profile_context += f" They have skills in: {user_profile['Skills']}."
            if user_profile.get('Job_Experience'):
                profile_context += f" Their job experience includes: {user_profile['Job_Experience']}."
            if user_profile.get('Education'):
                profile_context += f" Their educational background is: {user_profile['Education']}."
            
            # Add conversation history context if available
            if conversation_analysis:
                if conversation_analysis.get("primary_interests"):
                    interests = [i[0] for i in conversation_analysis["primary_interests"]]
                    profile_context += f" Based on past conversations, they frequently ask about: {', '.join(interests)}."
                
                if conversation_analysis.get("message_count", 0) > 5:
                    profile_context += " They have had several conversations with the system already."
            
            return profile_context
            
        except Exception as e:
            logger.error(f"Error creating personalized prompt: {e}")
            return ""
    
    async def _make_async_generator(self, sync_generator):
        """Convert sync generator to async generator."""
        for item in sync_generator:
            yield item
            await asyncio.sleep(0)  # Allow other tasks to run


def create_response_generator(azure_client: AzureOpenAIClient, 
                            search_client: AzureSearchClient,
                            llm: dspy.LM,
                            user_profile_service: IUserProfileService,
                            context_analyzer: IContextAnalyzer) -> IResponseGenerator:
    """Factory function for creating response generator."""
    return ResponseGeneratorService(azure_client, search_client, llm, user_profile_service, context_analyzer)
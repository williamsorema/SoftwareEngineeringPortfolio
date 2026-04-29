"""
Async question classifier service.
"""
import asyncio
import logging
from typing import Optional
import dspy

from ..interfaces.base import (
    IQuestionClassifier, QuestionClassification, QuestionType, 
    ConversationContext, ReplyType
)
from ..dspy_components.modules import RAGAwareClarificationModule, ReplyClassifier, ITQuestionClassifier
from ..core.dependency_container import get_container


logger = logging.getLogger(__name__)


class QuestionClassifierService(IQuestionClassifier):
    """Service for classifying questions and managing clarifications."""
    
    def __init__(self, llm: dspy.LM, search_client=None):
        self.llm = llm
        self.rag_aware_clarification_module = RAGAwareClarificationModule()
        self.reply_classifier = ReplyClassifier()
        self.it_classifier = ITQuestionClassifier()
        self.search_client = search_client
        
        # Common IT keywords for classification (simplified)
        self.it_keywords = [
            "vpn", "printer", "password", "network", "server", "install", "computer",
            "error", "setup", "config", "connect", "wifi", "software", "hardware",
            "laptop", "desktop", "monitor", "keyboard", "mouse", "device", "driver",
            "update", "upgrade", "security", "malware", "virus", "firewall", "router",
            "modem", "internet", "email", "account", "login", "system", "boot", "crash",
            "freeze", "slow", "performance", "backup", "restore", "data", "file", "folder",
            "application", "program", "windows", "mac", "linux", "ios", "android", "apple",
            "log in", "sign in", "authentication", "credentials", "access", "permission",
            "sync", "cloud", "storage", "database", "browser", "chrome", "firefox", "safari",
            "office", "excel", "word", "powerpoint", "teams", "outlook", "onedrive", "sharepoint"
        ]
        
        # Common greetings (simplified)
        self.greetings = [
            "hi", "hello", "hey", "heya", "yo", "greetings",
            "good morning", "good afternoon", "good evening", "howdy"
        ]
    
    async def classify_question(self, question: str, context: ConversationContext) -> QuestionClassification:
        """
        Classify a question and determine if clarification is needed.
        
        Args:
            question: The user's question
            context: Conversation context
            
        Returns:
            QuestionClassification with type and clarification info
        """
        try:
            # Check for greetings first
            if self._is_greeting(question):
                return QuestionClassification(
                    question_type=QuestionType.GREETING,
                    confidence=1.0
                )
            
            # Check if it's IT-related using DSPy classifier
            is_it_related, reasoning = await self._classify_it_question_with_dspy(question, context)
            if not is_it_related:
                logger.info(f"Question classified as non-IT: {reasoning}")
                return QuestionClassification(
                    question_type=QuestionType.NON_IT,
                    confidence=0.8
                )
            
            # Check if question needs clarification using RAG-aware semantic logic
            clarifying_question = await self._check_for_clarification_with_semantics(question, context)
            
            if clarifying_question:
                return QuestionClassification(
                    question_type=QuestionType.VAGUE,
                    confidence=0.8,
                    clarifying_question=clarifying_question
                )
            else:
                return QuestionClassification(
                    question_type=QuestionType.CLEAR,
                    confidence=0.9
                )
                
        except Exception as e:
            logger.error(f"Error classifying question: {e}")
            # Fallback to assuming it's a clear IT question
            return QuestionClassification(
                question_type=QuestionType.CLEAR,
                confidence=0.5
            )
    
    async def classify_reply(self, original_question: str, clarifying_question: str, 
                           user_reply: str) -> ReplyType:
        """
        Classify a user's reply to a clarifying question.
        
        Args:
            original_question: The user's original question
            clarifying_question: The clarifying question asked
            user_reply: The user's reply
            
        Returns:
            ReplyType classification
        """
        try:
            # Simple heuristic classification when LM is not available
            if not hasattr(dspy.settings, 'lm') or dspy.settings.lm is None:
                logger.debug("No LM configured, using heuristic reply classification")
                # Simple heuristics
                if any(word in user_reply.lower() for word in ["?", "how", "what", "when", "where", "why"]):
                    return ReplyType.IS_A_NEW_QUESTION
                elif len(user_reply.strip()) < 10:
                    return ReplyType.IS_UNRELATED_STATEMENT
                else:
                    return ReplyType.IS_AN_ANSWER
            
            # Run DSPy classification in a thread to make it async
            with dspy.context(lm=self.llm):
                classification = await asyncio.to_thread(
                    self.reply_classifier.forward,
                    original_question, clarifying_question, user_reply
                )
            
            # Convert string result to enum
            classification_str = classification.upper()
            if "IS_AN_ANSWER" in classification_str:
                return ReplyType.IS_AN_ANSWER
            elif "IS_A_NEW_QUESTION" in classification_str:
                return ReplyType.IS_A_NEW_QUESTION
            else:
                return ReplyType.IS_UNRELATED_STATEMENT
                
        except Exception as e:
            logger.error(f"Error classifying reply: {e}")
            # Fallback to assuming it's an answer
            return ReplyType.IS_AN_ANSWER
    
    def _is_greeting(self, question: str) -> bool:
        """Check if the message is a greeting."""
        cleaned_question = question.lower().strip("!?. ")
        return cleaned_question in self.greetings
    
    def _is_it_issue(self, question: str) -> bool:
        """Check if the question is IT-related."""
        # Check for IT keywords
        if any(keyword.lower() in question.lower() for keyword in self.it_keywords):
            return True
        
        # Check for follow-up question patterns that are likely IT-related
        follow_up_patterns = [
            "more details", "more information", "specific steps", "how to", "what are",
            "can you", "could you", "please explain", "tell me more", "give me",
            "show me", "help me", "assist me", "guide me", "walk me through"
        ]
        
        question_lower = question.lower()
        if any(pattern in question_lower for pattern in follow_up_patterns):
            return True
        
        return False
    
    async def _check_for_clarification_with_semantics(self, question: str, context: ConversationContext) -> Optional[str]:
        """
        Check if a question needs clarification using semantic understanding and RAG analysis.
        
        Args:
            question: The user's question
            context: Conversation context
            
        Returns:
            Clarifying question if needed, None otherwise
        """
        try:
            # Skip clarification for follow-up conversations
            if context.conversation_history:
                logger.info("Follow-up question detected, skipping clarification check")
                return None
            
            # Get RAG context information using semantic analysis
            has_relevant_docs, doc_analysis = await self._analyze_rag_context_semantically(question, context)
            
            logger.info(f"Semantic RAG analysis: has_docs={has_relevant_docs}, analysis='{doc_analysis}'")
            
            # Important: If we found documents but they were filtered out as irrelevant,
            # treat this as "no relevant docs" for clarification purposes
            if "no highly relevant documents" in doc_analysis.lower() or "not relevant" in doc_analysis.lower():
                has_relevant_docs = False
                doc_analysis = "no relevant documents found after relevance check"
                logger.info("Documents were filtered out as irrelevant, treating as no relevant docs for clarification")
            
            # Use RAG-aware clarification module with semantic understanding
            if hasattr(dspy.settings, 'lm') and dspy.settings.lm is not None:
                with dspy.context(lm=self.llm):
                    # Get comprehensive semantic analysis
                    analysis = await asyncio.to_thread(
                        self.rag_aware_clarification_module.analyze_with_semantics,
                        question, has_relevant_docs, doc_analysis
                    )
                
                logger.info(f"Semantic clarification analysis: {analysis}")
                
                return analysis.get('clarifying_question')
            else:
                logger.debug("No LM configured, using simple fallback")
                return await self._simple_fallback_check(question, has_relevant_docs)
            
        except Exception as e:
            logger.error(f"Error in semantic clarification check: {e}")
            return None
    
    async def _analyze_rag_context_semantically(self, question: str, context: ConversationContext) -> tuple[bool, str]:
        """
        Analyze RAG context using semantic understanding when available.
        
        Args:
            question: The user's question
            context: Conversation context
            
        Returns:
            Tuple of (has_relevant_docs, semantic_analysis)
        """
        try:
            if not self.search_client:
                return False, "no search client available"
            
            # Perform search
            if context.session_id:
                results = self.search_client.search_combined(question, session_id=context.session_id)
            else:
                results = self.search_client.search_semantic(question)
            
            # Use semantic analysis through RAG service
            from services.rag_service import RAGService
            rag_service = RAGService()
            using_rag, docs = rag_service.process_search_results(
                results, question, 
                session_id=context.session_id, 
                user_id=context.user_id
            )
            
            if not using_rag or not docs:
                # Check if we had documents that were filtered out
                all_docs = results.get("combined_value", []) or results.get("value", [])
                if all_docs:
                    logger.info(f"Had {len(all_docs)} documents but none were highly relevant after filtering")
                    return False, "no highly relevant documents found after relevance filtering"
                else:
                    return False, "no relevant documents found"
            
            # Use semantic analysis to understand document specificity
            doc_analysis = self._get_semantic_document_analysis(docs, question, rag_service)
            
            logger.info(f"Found {len(docs)} relevant documents with semantic analysis: {doc_analysis}")
            return True, doc_analysis
            
        except Exception as e:
            logger.error(f"Error in semantic RAG analysis: {e}")
            return False, f"error: {str(e)}"
    
    def _get_semantic_document_analysis(self, docs: list, question: str, rag_service) -> str:
        """
        Get semantic analysis of document specificity.
        
        Args:
            docs: List of documents
            question: User's question
            rag_service: RAG service instance
            
        Returns:
            Semantic description of document analysis
        """
        try:
            # Extract products from documents using semantic understanding
            doc_products = rag_service._extract_products_from_docs(docs)
            
            # Get query analysis
            if hasattr(rag_service, '_get_semantic_analyzer') and rag_service._get_semantic_analyzer():
                analyzer = rag_service._get_semantic_analyzer()
                query_analysis = analyzer.analyze_query_context(question)
                
                if doc_products and query_analysis['is_generic']:
                    return f"specific documents about {', '.join(doc_products[:3])} for generic query"
                elif doc_products:
                    return f"documents about {', '.join(doc_products[:3])}"
                else:
                    return "general documentation"
            else:
                # Fallback
                if doc_products:
                    return f"specific to {', '.join(doc_products[:3])}"
                else:
                    return "general documentation"
                    
        except Exception as e:
            logger.warning(f"Error in semantic document analysis: {e}")
            return "mixed content"
    
    async def _simple_fallback_check(self, question: str, has_relevant_docs: bool) -> Optional[str]:
        """
        Simple fallback when semantic analysis is not available.
        
        Args:
            question: The user's question
            has_relevant_docs: Whether relevant documents were found
            
        Returns:
            Clarifying question if needed, None otherwise
        """
        # Simple heuristic: short questions with generic terms
        question_lower = question.lower()
        generic_terms = ["help", "issue", "problem", "broken", "not working", "reset", "fix"]
        
        is_short_and_generic = (
            len(question.split()) <= 5 and 
            any(term in question_lower for term in generic_terms)
        )
        
        if is_short_and_generic:
            if has_relevant_docs:
                return "To provide the most relevant help, could you tell me more about the specific system or device you're working with?"
            else:
                return "Could you provide more details about the specific issue you're experiencing?"
        
        return None
    
    async def _classify_it_question_with_dspy(self, question: str, context: ConversationContext) -> tuple[bool, str]:
        """
        Use DSPy to classify if a question is IT-related, with fallback to keyword matching.
        
        Args:
            question: The user's question
            context: Conversation context (to check for file attachments)
            
        Returns:
            Tuple of (is_it_related, reasoning)
        """
        try:
            # Check if there are file attachments in the context
            has_file_attachment = bool(context.session_id and hasattr(context, 'has_files') and context.has_files)
            
            # Use DSPy classifier if LM is available
            if hasattr(dspy.settings, 'lm') and dspy.settings.lm is not None:
                with dspy.context(lm=self.llm):
                    is_it_related, reasoning = await asyncio.to_thread(
                        self.it_classifier.forward,
                        question, has_file_attachment
                    )
                logger.info(f"DSPy IT classification: {is_it_related}, reasoning: {reasoning}")
                return is_it_related, reasoning
            else:
                # Fallback to enhanced keyword matching
                logger.debug("No LM configured, using enhanced keyword fallback")
                return self._enhanced_keyword_it_check(question, has_file_attachment)
                
        except Exception as e:
            logger.error(f"Error in DSPy IT classification: {e}")
            # Fallback to enhanced keyword matching
            has_file_attachment = bool(context.session_id and hasattr(context, 'has_files') and context.has_files)
            return self._enhanced_keyword_it_check(question, has_file_attachment)
    
    def _enhanced_keyword_it_check(self, question: str, has_file_attachment: bool) -> tuple[bool, str]:
        """
        Enhanced keyword-based IT classification as fallback.
        
        Args:
            question: The user's question
            has_file_attachment: Whether a file was uploaded
            
        Returns:
            Tuple of (is_it_related, reasoning)
        """
        question_lower = question.lower()
        
        # If there's a file attachment and it's analysis-related, likely IT
        if has_file_attachment and any(word in question_lower for word in 
                                     ["analyze", "review", "check", "look at", "examine", "scan"]):
            return True, "File analysis request likely IT-related"
        
        # Check for IT keywords (keeping the existing logic as fallback)
        if self._is_it_issue(question):
            return True, "Contains IT-related keywords"
        
        # Be more inclusive for certain patterns
        inclusive_patterns = [
            "reset", "restart", "reboot", "configure", "setup", "install",
            "troubleshoot", "fix", "repair", "broken", "not working",
            "won't work", "can't access", "login", "password"
        ]
        
        if any(pattern in question_lower for pattern in inclusive_patterns):
            return True, "Contains common IT support patterns"
        
        return False, "No IT-related indicators found"


def create_question_classifier(llm: dspy.LM, search_client=None) -> IQuestionClassifier:
    """Factory function for creating question classifier."""
    return QuestionClassifierService(llm, search_client)
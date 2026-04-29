"""
Base interfaces for AI service components.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, AsyncGenerator, Any
from dataclasses import dataclass
from enum import Enum


class QuestionType(Enum):
    GREETING = "greeting"
    IT_ISSUE = "it_issue"
    NON_IT = "non_it"
    VAGUE = "vague"
    CLEAR = "clear"


class ConversationState(Enum):
    AWAITING_INITIAL_PROMPT = "AWAITING_INITIAL_PROMPT"
    AWAITING_CLARIFICATION = "AWAITING_CLARIFICATION"
    CONVERSING = "CONVERSING"


class ReplyType(Enum):
    IS_AN_ANSWER = "IS_AN_ANSWER"
    IS_A_NEW_QUESTION = "IS_A_NEW_QUESTION"
    IS_UNRELATED_STATEMENT = "IS_UNRELATED_STATEMENT"


@dataclass
class ConversationContext:
    session_id: Optional[str]
    user_id: Optional[str]
    conversation_history: List[Dict[str, Any]]
    current_state: ConversationState
    persona: Optional[str] = None
    learning_style: Optional[str] = None
    wizard_help_needed: Optional[str] = None
    wizard_stage: Optional[str] = None
    wizard_issue_type: Optional[str] = None
    wizard_issue_context: Optional[str] = None
    wizard_device: Optional[str] = None
    wizard_software: Optional[str] = None
    wizard_system_prompt: Optional[str] = None


@dataclass
class QuestionClassification:
    question_type: QuestionType
    confidence: float
    clarifying_question: Optional[str] = None
    missing_info: Optional[str] = None


@dataclass
class ContextAnalysis:
    is_context_dependent: bool
    key_topics: List[str]
    previous_documents: List[str]
    enhanced_query: Optional[str] = None


@dataclass
class GenerationRequest:
    question: str
    context: ConversationContext
    classification: QuestionClassification
    context_analysis: Optional[ContextAnalysis] = None
    immediate_file_content: Optional[Dict] = None
    mock: bool = False


@dataclass
class GenerationResponse:
    content: str
    has_uncertainty: bool
    processing_time_ms: int
    used_rag: bool
    sources: List[Dict[str, Any]]


class IQuestionClassifier(ABC):
    """Interface for question classification and validation."""
    
    @abstractmethod
    async def classify_question(self, question: str, context: ConversationContext) -> QuestionClassification:
        """Classify a question and determine if clarification is needed."""
        pass
    
    @abstractmethod
    async def classify_reply(self, original_question: str, clarifying_question: str, 
                           user_reply: str) -> ReplyType:
        """Classify a user's reply to a clarifying question."""
        pass


class IContextAnalyzer(ABC):
    """Interface for conversation context analysis."""
    
    @abstractmethod
    async def analyze_context(self, question: str, context: ConversationContext) -> ContextAnalysis:
        """Analyze conversation context and build enhanced search queries."""
        pass
    
    @abstractmethod
    async def extract_key_topics(self, conversation_history: List[Dict]) -> List[str]:
        """Extract key topics from conversation history."""
        pass
    
    @abstractmethod
    async def get_previous_documents(self, conversation_history: List[Dict]) -> List[str]:
        """Extract previously referenced documents."""
        pass


class IResponseGenerator(ABC):
    """Interface for response generation."""
    
    @abstractmethod
    async def generate_response(self, request: GenerationRequest) -> AsyncGenerator[str, None]:
        """Generate a streaming response."""
        pass
    
    @abstractmethod
    async def generate_response_sync(self, request: GenerationRequest) -> GenerationResponse:
        """Generate a non-streaming response."""
        pass


class IUserProfileService(ABC):
    """Interface for user profile and personalization."""
    
    @abstractmethod
    async def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get user profile data."""
        pass
    
    @abstractmethod
    async def get_cohort_data(self, user_id: str, issue_category: Optional[str] = None) -> List[str]:
        """Get cohort data for personalization."""
        pass
    
    @abstractmethod
    async def analyze_conversation_history(self, conversation_history: List[Dict]) -> Dict:
        """Analyze conversation history for personalization."""
        pass


class ISessionManager(ABC):
    """Interface for session state management."""
    
    @abstractmethod
    async def get_session_state(self, session_id: str) -> ConversationState:
        """Get current session state."""
        pass
    
    @abstractmethod
    async def update_session_state(self, session_id: str, new_state: ConversationState) -> None:
        """Update session state."""
        pass


class ICacheService(ABC):
    """Interface for caching operations."""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Set value in cache with optional TTL."""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        pass


class IConversationPipeline(ABC):
    """Interface for the main conversation pipeline."""
    
    @abstractmethod
    async def process_question(self, question: str, context: ConversationContext,
                             immediate_file_content: Optional[Dict] = None,
                             mock: bool = False, stream: bool = False) -> Any:
        """Process a question through the full pipeline."""
        pass


class ITitleGeneratorService(ABC):
    """Interface for generating chat session titles."""
    
    @abstractmethod
    def generate_title(self, user_question: str, ai_response: str) -> str:
        """Generate a concise title for a chat conversation."""
        pass
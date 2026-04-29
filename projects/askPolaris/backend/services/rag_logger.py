"""
RAG-specific logging configuration and utilities.
Provides structured logging for RAG pipeline operations and performance metrics.
"""
import json
import logging
import os
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from logging.handlers import RotatingFileHandler


@dataclass
class RAGSearchMetrics:
    """Metrics for RAG search operations."""
    query_original: str
    query_enhanced: Optional[str] = None
    search_latency_ms: Optional[float] = None
    total_documents_found: int = 0
    general_index_results: int = 0
    chatmedia_index_results: int = 0
    combined_results: int = 0
    top_scores: List[float] = None
    search_timestamp: str = None
    
    def __post_init__(self):
        if self.search_timestamp is None:
            self.search_timestamp = datetime.utcnow().isoformat()
        if self.top_scores is None:
            self.top_scores = []


@dataclass
class RAGProcessingMetrics:
    """Metrics for RAG processing and decision making."""
    using_rag: bool = False
    rag_decision_reasoning: str = ""
    relevance_check_latency_ms: Optional[float] = None
    documents_pre_filter: int = 0
    documents_post_filter: int = 0
    semantic_analysis_used: bool = False
    is_query_generic: Optional[bool] = None
    generic_reasoning: str = ""
    detected_products: List[str] = None
    has_uploaded_files: bool = False
    is_followup_question: bool = False
    previous_documents: List[str] = None
    processing_timestamp: str = None
    
    def __post_init__(self):
        if self.processing_timestamp is None:
            self.processing_timestamp = datetime.utcnow().isoformat()
        if self.detected_products is None:
            self.detected_products = []
        if self.previous_documents is None:
            self.previous_documents = []


@dataclass
class RAGPerformanceMetrics:
    """Performance metrics for RAG operations."""
    total_latency_ms: float
    search_phase_ms: float
    processing_phase_ms: float
    relevance_assessment_ms: float
    prompt_building_ms: float
    token_usage: Dict[str, int] = None
    memory_usage_mb: Optional[float] = None
    cache_hits: int = 0
    cache_misses: int = 0
    
    def __post_init__(self):
        if self.token_usage is None:
            self.token_usage = {}


@dataclass
class ChatbotRequestMetrics:
    """Metrics for chatbot request processing."""
    endpoint: str
    user_id: str
    session_id: str
    question_hash: str
    has_file_upload: bool = False
    file_content_length: int = 0
    file_type: Optional[str] = None
    stream_mode: bool = False
    mock_mode: bool = False
    persona: Optional[str] = None
    learning_style: Optional[str] = None
    conversation_history_length: int = 0
    request_timestamp: str = None
    
    def __post_init__(self):
        if self.request_timestamp is None:
            self.request_timestamp = datetime.utcnow().isoformat()


@dataclass
class ChatbotResponseMetrics:
    """Metrics for chatbot response generation."""
    response_type: str  # "streaming", "sync", "error"
    response_length: int = 0
    generation_latency_ms: float = 0.0
    temperature_used: float = 0.0
    temperature_reasoning: str = ""
    uncertainty_detected: bool = False
    follow_up_generated: bool = False
    model_used: Optional[str] = None
    token_usage: Dict[str, int] = None
    response_timestamp: str = None
    
    def __post_init__(self):
        if self.response_timestamp is None:
            self.response_timestamp = datetime.utcnow().isoformat()
        if self.token_usage is None:
            self.token_usage = {}


@dataclass
class RAGOperationLog:
    """Complete RAG operation log entry."""
    session_id: str
    user_id: str
    operation_id: str
    question: str
    search_metrics: RAGSearchMetrics
    processing_metrics: RAGProcessingMetrics
    performance_metrics: RAGPerformanceMetrics
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat()


@dataclass
class ChatbotConversationMetrics:
    """Metrics for complete conversation flow."""
    session_id: str
    user_id: str
    operation_id: str
    question: str
    request_metrics: ChatbotRequestMetrics
    response_metrics: ChatbotResponseMetrics
    rag_metrics: Optional[RAGOperationLog] = None
    ai_service_metrics: Optional[Dict[str, Any]] = None
    error_info: Optional[Dict[str, str]] = None
    total_latency_ms: float = 0.0
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat()


class RAGLogger:
    """
    Specialized logger for RAG operations with structured logging and metrics collection.
    New consolidated 2-file structure: chatbot.log (main) + chatbot_debug.log (detailed)
    """
    
    def __init__(self, log_directory: str = "logs"):
        self.log_directory = log_directory
        self._ensure_log_directory()
        
        # New consolidated logging structure
        self.main_logger = self._setup_structured_logger("chatbot_main", "chatbot.log")
        self.debug_logger = self._setup_structured_logger("chatbot_debug", "chatbot_debug.log")
        
        # Keep legacy loggers for backward compatibility during transition
        self.search_logger = self._setup_logger("rag_search", "rag_search.log")
        self.processing_logger = self._setup_logger("rag_processing", "rag_processing.log")
        self.performance_logger = self._setup_logger("rag_performance", "rag_performance.log")
        self.operations_logger = self._setup_logger("rag_operations", "rag_operations.log")
        self.conversation_logger = self._setup_logger("chatbot_conversations", "chatbot_conversations.log")
        self.error_logger = self._setup_logger("ai_service_errors", "ai_service_errors.log")
        self.response_logger = self._setup_logger("response_generation", "response_generation.log")
        self.interaction_logger = self._setup_logger("user_interactions", "user_interactions.log")
        
        # General RAG logger for backward compatibility
        self.logger = logging.getLogger("rag_service")
        self.logger.setLevel(logging.INFO)
        
        # Add file handler if not already present
        if not any(isinstance(handler, RotatingFileHandler) for handler in self.logger.handlers):
            rag_handler = RotatingFileHandler(
                os.path.join(self.log_directory, "rag_general.log"),
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            )
            rag_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(rag_handler)
    
    def _ensure_log_directory(self):
        """Ensure log directory exists."""
        if not os.path.exists(self.log_directory):
            os.makedirs(self.log_directory)
    
    def _setup_logger(self, logger_name: str, filename: str) -> logging.Logger:
        """Set up a structured logger with JSON formatting."""
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.INFO)
        
        # Avoid duplicate handlers
        if logger.handlers:
            return logger
        
        # Create rotating file handler
        file_handler = RotatingFileHandler(
            os.path.join(self.log_directory, filename),
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        
        # Custom JSON formatter
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    'timestamp': datetime.utcnow().isoformat(),
                    'level': record.levelname,
                    'logger': record.name,
                    'message': record.getMessage(),
                }
                
                # Add extra fields if present
                if hasattr(record, 'extra_fields'):
                    log_entry.update(record.extra_fields)
                    
                return json.dumps(log_entry)
        
        file_handler.setFormatter(JSONFormatter())
        logger.addHandler(file_handler)
        
        return logger
    
    def _setup_structured_logger(self, logger_name: str, filename: str) -> logging.Logger:
        """Set up a structured logger with consistent JSON formatting for new consolidated structure."""
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.INFO)
        
        # Avoid duplicate handlers
        if logger.handlers:
            return logger
        
        # Create rotating file handler
        file_handler = RotatingFileHandler(
            os.path.join(self.log_directory, filename),
            maxBytes=20*1024*1024,  # 20MB for main logs
            backupCount=10
        )
        
        # Structured JSON formatter for new format
        class StructuredJSONFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    'timestamp': datetime.utcnow().isoformat(),
                    'level': record.levelname,
                    'type': getattr(record, 'log_type', 'unknown'),
                    'session_id': getattr(record, 'session_id', None),
                    'user_id': getattr(record, 'user_id', None),
                    'operation_id': getattr(record, 'operation_id', None),
                    'data': getattr(record, 'data', {}),
                    'timing': getattr(record, 'timing', None)
                }
                
                # Remove None values for cleaner logs
                log_entry = {k: v for k, v in log_entry.items() if v is not None}
                
                return json.dumps(log_entry)
        
        file_handler.setFormatter(StructuredJSONFormatter())
        logger.addHandler(file_handler)
        
        return logger
    
    def log_search_operation(self, metrics: RAGSearchMetrics, session_id: str, user_id: str):
        """Log search operation with structured metrics."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'search',
            'metrics': asdict(metrics)
        }
        
        self.search_logger.info(
            f"RAG Search - Query: '{metrics.query_original}' | "
            f"Results: {metrics.total_documents_found} | "
            f"Latency: {metrics.search_latency_ms}ms",
            extra={'extra_fields': extra_fields}
        )
    
    def log_processing_operation(self, metrics: RAGProcessingMetrics, session_id: str, user_id: str):
        """Log processing operation with structured metrics."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'processing',
            'metrics': asdict(metrics)
        }
        
        self.processing_logger.info(
            f"RAG Processing - Using RAG: {metrics.using_rag} | "
            f"Generic: {metrics.is_query_generic} | "
            f"Docs: {metrics.documents_pre_filter}→{metrics.documents_post_filter}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_performance_metrics(self, metrics: RAGPerformanceMetrics, session_id: str, user_id: str):
        """Log performance metrics."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'performance',
            'metrics': asdict(metrics)
        }
        
        self.performance_logger.info(
            f"RAG Performance - Total: {metrics.total_latency_ms}ms | "
            f"Search: {metrics.search_phase_ms}ms | "
            f"Processing: {metrics.processing_phase_ms}ms | "
            f"Cache: {metrics.cache_hits} hits / {metrics.cache_misses} misses",
            extra={'extra_fields': extra_fields}
        )
    
    def log_complete_operation(self, operation_log: RAGOperationLog):
        """Log complete RAG operation with all metrics."""
        extra_fields = {
            'operation_log': asdict(operation_log)
        }
        
        self.operations_logger.info(
            f"RAG Complete Operation - Session: {operation_log.session_id} | "
            f"User: {operation_log.user_id} | "
            f"Question: '{operation_log.question}' | "
            f"Using RAG: {operation_log.processing_metrics.using_rag} | "
            f"Total Time: {operation_log.performance_metrics.total_latency_ms}ms",
            extra={'extra_fields': extra_fields}
        )
    
    def log_document_relevance(self, doc_title: str, doc_score: float, is_relevant: bool, 
                             reasoning: str, session_id: str, user_id: str):
        """Log individual document relevance assessment."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'document_relevance',
            'document_title': doc_title,
            'document_score': doc_score,
            'is_relevant': is_relevant,
            'reasoning': reasoning
        }
        
        self.processing_logger.info(
            f"Document Relevance - '{doc_title}' | "
            f"Score: {doc_score} | "
            f"Relevant: {is_relevant} | "
            f"Reason: {reasoning}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_rag_decision(self, question: str, using_rag: bool, reasoning: str, 
                        doc_count: int, session_id: str, user_id: str):
        """Log RAG usage decision."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'rag_decision',
            'question': question,
            'using_rag': using_rag,
            'reasoning': reasoning,
            'document_count': doc_count
        }
        
        self.processing_logger.info(
            f"RAG Decision - Question: '{question}' | "
            f"Using RAG: {using_rag} | "
            f"Docs: {doc_count} | "
            f"Reason: {reasoning}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_semantic_analysis(self, operation: str, input_text: str, result: Any, 
                            confidence: Optional[float], session_id: str, user_id: str):
        """Log semantic analysis operations."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'semantic_analysis',
            'analysis_operation': operation,
            'input_text': input_text,
            'result': result,
            'confidence': confidence
        }
        
        self.processing_logger.info(
            f"Semantic Analysis - {operation} | "
            f"Input: '{input_text}' | "
            f"Result: {result} | "
            f"Confidence: {confidence}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_chatbot_request(self, metrics: ChatbotRequestMetrics):
        """Log chatbot request with structured metrics."""
        extra_fields = {
            'session_id': metrics.session_id,
            'user_id': metrics.user_id,
            'operation_type': 'chatbot_request',
            'metrics': asdict(metrics)
        }
        
        self.interaction_logger.info(
            f"Chatbot Request - Endpoint: {metrics.endpoint} | "
            f"User: {metrics.user_id} | "
            f"Session: {metrics.session_id} | "
            f"Stream: {metrics.stream_mode} | "
            f"File Upload: {metrics.has_file_upload}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_chatbot_response(self, metrics: ChatbotResponseMetrics, session_id: str, user_id: str):
        """Log chatbot response generation metrics."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'chatbot_response',
            'metrics': asdict(metrics)
        }
        
        self.response_logger.info(
            f"Chatbot Response - Type: {metrics.response_type} | "
            f"Length: {metrics.response_length} | "
            f"Latency: {metrics.generation_latency_ms}ms | "
            f"Temperature: {metrics.temperature_used} | "
            f"Uncertainty: {metrics.uncertainty_detected}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_complete_conversation(self, metrics: ChatbotConversationMetrics):
        """Log complete conversation flow with all metrics."""
        extra_fields = {
            'conversation_metrics': asdict(metrics)
        }
        
        self.conversation_logger.info(
            f"Complete Conversation - Session: {metrics.session_id} | "
            f"User: {metrics.user_id} | "
            f"Question: '{metrics.question}' | "
            f"Response Type: {metrics.response_metrics.response_type} | "
            f"Total Time: {metrics.total_latency_ms}ms | "
            f"Had Error: {metrics.error_info is not None}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_ai_service_error(self, error_type: str, error_message: str, error_context: Dict[str, Any],
                           session_id: str, user_id: str, operation_id: str):
        """Log AI service errors with context."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_id': operation_id,
            'operation_type': 'ai_service_error',
            'error_type': error_type,
            'error_message': error_message,
            'error_context': error_context
        }
        
        self.error_logger.error(
            f"AI Service Error - Type: {error_type} | "
            f"Session: {session_id} | "
            f"User: {user_id} | "
            f"Operation: {operation_id} | "
            f"Message: {error_message}",
            extra={'extra_fields': extra_fields}
        )
    
    def log_user_interaction_pattern(self, session_id: str, user_id: str, 
                                   interaction_type: str, interaction_data: Dict[str, Any]):
        """Log user interaction patterns for behavior analysis."""
        extra_fields = {
            'session_id': session_id,
            'user_id': user_id,
            'operation_type': 'user_interaction',
            'interaction_type': interaction_type,
            'interaction_data': interaction_data
        }
        
        self.interaction_logger.info(
            f"User Interaction - Type: {interaction_type} | "
            f"Session: {session_id} | "
            f"User: {user_id}",
            extra={'extra_fields': extra_fields}
        )
    
    # New comprehensive RAG logging methods for consolidated structure
    
    def log_rag_search(self, session_id: str, user_id: str, operation_id: str, 
                       question: str, search_results: List[Dict], timing: Optional[Dict] = None):
        """Log RAG search operation with comprehensive document details."""
        
        # Prepare search results data
        documents = []
        for result in search_results:
            documents.append({
                'name': result.get('title', 'Unknown'),
                'initial_score': result.get('score', 0.0),
                'type': result.get('type', 'unknown'),
                'source': result.get('source', 'unknown')
            })
        
        search_data = {
            'question': question,
            'total_documents_found': len(search_results),
            'documents': documents,
            'top_score': max([doc['initial_score'] for doc in documents]) if documents else 0.0
        }
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'rag_search'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = search_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_rag_analysis(self, session_id: str, user_id: str, operation_id: str,
                        documents_analyzed: List[Dict], timing: Optional[Dict] = None):
        """Log RAG document analysis with full reasoning for each document."""
        
        # Prepare analysis data with full reasoning
        analysis_data = {
            'documents_analyzed': len(documents_analyzed),
            'documents': documents_analyzed,  # Full document details with reasoning
            'relevant_documents': len([d for d in documents_analyzed if d.get('fine_grained_relevant')])
        }
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'rag_analysis'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = analysis_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_rag_decision(self, session_id: str, user_id: str, operation_id: str,
                        using_rag: bool, decision_reasoning: str, 
                        search_summary: Dict, timing: Optional[Dict] = None):
        """Log final RAG decision with comprehensive justification."""
        
        decision_data = {
            'using_rag': using_rag,
            'decision_reasoning': decision_reasoning,
            'search_summary': search_summary,
            'documents_found': search_summary.get('total_docs', 0),
            'documents_relevant': search_summary.get('relevant_docs', 0)
        }
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'rag_decision'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = decision_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_rag_context_building(self, session_id: str, user_id: str, operation_id: str,
                                selected_documents: List[Dict], context_length: int,
                                timing: Optional[Dict] = None):
        """Log RAG context building from selected documents."""
        
        context_data = {
            'selected_documents': selected_documents,
            'context_length': context_length,
            'documents_used': len(selected_documents)
        }
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'rag_context'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = context_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_request(self, session_id: str, user_id: str, operation_id: str,
                   question: str, request_params: Dict, timing: Optional[Dict] = None):
        """Log incoming request with all parameters."""
        
        request_data = {
            'question': question,
            'persona': request_params.get('persona'),
            'learning_style': request_params.get('learning_style'),
            'stream_mode': request_params.get('stream_mode', False),
            'has_file_upload': request_params.get('has_file_upload', False),
            'conversation_history_length': request_params.get('conversation_history_length', 0)
        }
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'request'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = request_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_response(self, session_id: str, user_id: str, operation_id: str,
                    response_data: Dict, timing: Optional[Dict] = None):
        """Log response generation with comprehensive metrics."""
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'response'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = response_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_error(self, session_id: str, user_id: str, operation_id: str,
                 error_type: str, error_message: str, error_context: Dict,
                 timing: Optional[Dict] = None):
        """Log errors with full context."""
        
        error_data = {
            'error_type': error_type,
            'error_message': error_message,
            'error_context': error_context
        }
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.ERROR,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'error'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = error_data
        record.timing = timing
        
        self.main_logger.handle(record)
    
    def log_conversation_complete(self, session_id: str, user_id: str, operation_id: str,
                                 conversation_summary: Dict, timing: Optional[Dict] = None):
        """Log complete conversation summary."""
        
        # Log to main file
        record = logging.LogRecord(
            name=self.main_logger.name,
            level=logging.INFO,
            pathname='',
            lineno=0,
            msg='',
            args=(),
            exc_info=None
        )
        record.log_type = 'complete'
        record.session_id = session_id
        record.user_id = user_id
        record.operation_id = operation_id
        record.data = conversation_summary
        record.timing = timing
        
        self.main_logger.handle(record)


class RAGPerformanceTracker:
    """
    Context manager for tracking RAG operation performance.
    """
    
    def __init__(self, operation_name: str):
        self.operation_name = operation_name
        self.start_time = None
        self.end_time = None
        self.phase_times = {}
        self.current_phase = None
        self.current_phase_start = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        if self.current_phase:
            self._end_current_phase()
    
    def start_phase(self, phase_name: str):
        """Start tracking a specific phase."""
        if self.current_phase:
            self._end_current_phase()
        
        self.current_phase = phase_name
        self.current_phase_start = time.time()
    
    def _end_current_phase(self):
        """End the current phase tracking."""
        if self.current_phase and self.current_phase_start:
            phase_duration = (time.time() - self.current_phase_start) * 1000  # Convert to ms
            self.phase_times[self.current_phase] = phase_duration
            self.current_phase = None
            self.current_phase_start = None
    
    def get_total_time_ms(self) -> float:
        """Get total operation time in milliseconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time) * 1000
        return 0.0
    
    def get_phase_time_ms(self, phase_name: str) -> float:
        """Get specific phase time in milliseconds."""
        return self.phase_times.get(phase_name, 0.0)


# Global RAG logger instance
_rag_logger = None

def get_rag_logger() -> RAGLogger:
    """Get the global RAG logger instance."""
    global _rag_logger
    if _rag_logger is None:
        _rag_logger = RAGLogger()
    return _rag_logger


def create_operation_id(session_id: str, timestamp: Optional[str] = None) -> str:
    """Create a unique operation ID for RAG operations."""
    if timestamp is None:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
    return f"rag_{session_id}_{timestamp}"


def create_chatbot_operation_id(session_id: str, timestamp: Optional[str] = None) -> str:
    """Create a unique operation ID for chatbot operations."""
    if timestamp is None:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
    return f"chatbot_{session_id}_{timestamp}"


def hash_question(question: str) -> str:
    """Create a hash of the question for logging purposes."""
    import hashlib
    return hashlib.md5(question.encode()).hexdigest()[:8]
"""
Service configuration and dependency injection setup.
"""
import logging
import dspy
from typing import Optional

from ..interfaces.base import (
    IQuestionClassifier, IContextAnalyzer, IResponseGenerator,
    IUserProfileService, ISessionManager, ICacheService, IConversationPipeline,
    ITitleGeneratorService
)
from ..components.question_classifier import create_question_classifier
from ..components.context_analyzer import create_context_analyzer
from ..components.response_generator import create_response_generator
from ..components.user_profile_service import create_user_profile_service
from ..components.session_manager import create_session_manager
from ..components.cache_service import create_cache_service
from ..components.conversation_pipeline import create_conversation_pipeline
from ..core.dependency_container import DependencyContainer
from ..title_generator import create_title_generator_service
from clients.azure_openai import AzureOpenAIClient
from clients.azure_search import AzureSearchClient
from config import (
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_DEPLOYMENT_NAME,
    AZURE_OPENAI_API_VERSION,
)


logger = logging.getLogger(__name__)


def configure_services(container: DependencyContainer, redis_url: Optional[str] = None) -> None:
    """
    Configure all services in the dependency container.
    
    Args:
        container: Dependency injection container
        redis_url: Optional Redis URL for caching
    """
    try:
        # Create Azure clients
        azure_client = AzureOpenAIClient()
        search_client = AzureSearchClient()
        
        # Create DSPy LM
        llm = dspy.LM(
            f"azure/{AZURE_OPENAI_DEPLOYMENT_NAME}",
            api_key=AZURE_OPENAI_API_KEY,
            api_base=AZURE_OPENAI_ENDPOINT,
            api_version=AZURE_OPENAI_API_VERSION,
        )
        
        # Configure DSPy globally
        dspy.settings.configure(lm=llm)
        
        # Register core services as singletons
        container.register_singleton(AzureOpenAIClient, azure_client)
        container.register_singleton(AzureSearchClient, search_client)
        container.register_singleton(dspy.LM, llm)
        
        # Register cache service
        cache_service = create_cache_service(redis_url)
        container.register_singleton(ICacheService, cache_service)
        
        # Register business services using factories
        container.register_factory(
            IQuestionClassifier, 
            lambda: create_question_classifier(container.get(dspy.LM), container.get(AzureSearchClient))
        )
        
        container.register_factory(
            IContextAnalyzer,
            lambda: create_context_analyzer(container.get(dspy.LM))
        )
        
        container.register_factory(
            IUserProfileService,
            lambda: create_user_profile_service(container.get(ICacheService))
        )
        
        container.register_factory(
            ISessionManager,
            lambda: create_session_manager(container.get(ICacheService))
        )
        
        container.register_factory(
            IResponseGenerator,
            lambda: create_response_generator(
                container.get(AzureOpenAIClient),
                container.get(AzureSearchClient),
                container.get(dspy.LM),
                container.get(IUserProfileService),
                container.get(IContextAnalyzer)
            )
        )
        
        container.register_factory(
            IConversationPipeline,
            lambda: create_conversation_pipeline(
                container.get(IQuestionClassifier),
                container.get(IContextAnalyzer),
                container.get(IResponseGenerator),
                container.get(ISessionManager),
                container.get(IUserProfileService)
            )
        )
        
        # Register title generator service
        container.register_factory(
            ITitleGeneratorService,
            lambda: create_title_generator_service(container.get(dspy.LM))
        )
        
        logger.info("Services configured successfully")
        
    except Exception as e:
        logger.error(f"Error configuring services: {e}")
        raise


def create_configured_container(redis_url: Optional[str] = None) -> DependencyContainer:
    """
    Create and configure a dependency container.
    
    Args:
        redis_url: Optional Redis URL for caching
        
    Returns:
        Configured dependency container
    """
    container = DependencyContainer()
    configure_services(container, redis_url)
    return container
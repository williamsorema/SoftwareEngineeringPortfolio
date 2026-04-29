"""
DSPy components for AI service.
"""
from .modules import (
    RAGAwareClarificationModule, ReplyClassifier, 
    ContextAnalyzer, SemanticQueryAnalyzer, DocumentRelevanceAssessor
)
from .signatures import (
    AssessQuestionWithRAG, GenerateClarifyingQuestion, ClassifyReply,
    DetectContextDependency, ExtractKeyTopics, ExtractDocumentReferences,
    BuildContextualQuery, ClassifyQuerySpecificity, DetectProductsAndSystems,
    AssessDocumentQueryRelevance
)
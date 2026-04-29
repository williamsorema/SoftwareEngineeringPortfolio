"""
DSPy modules for AI service components.
"""
import dspy
from .signatures import (
    AssessQuestionWithRAG, GenerateClarifyingQuestion, ClassifyReply,
    DetectContextDependency, ExtractKeyTopics, ExtractDocumentReferences,
    BuildContextualQuery, ClassifyQuerySpecificity, DetectProductsAndSystems,
    AssessDocumentQueryRelevance, GenerateConversationTitle, ClassifyITQuestion
)


class SemanticQueryAnalyzer(dspy.Module):
    """Semantic-based query analysis using LLM understanding instead of regex patterns."""
    
    def __init__(self):
        super().__init__()
        self.classify_specificity = dspy.Predict(ClassifyQuerySpecificity)
        self.detect_products = dspy.Predict(DetectProductsAndSystems)
    
    def is_query_generic(self, question: str) -> tuple[bool, str]:
        """
        Determine if a query is generic using semantic understanding.
        
        Returns:
            Tuple of (is_generic, reasoning)
        """
        result = self.classify_specificity(question=question)
        is_generic = result.specificity.lower() == 'generic'
        return is_generic, result.reasoning
    
    def detect_mentioned_products(self, question: str) -> tuple[list, str]:
        """
        Detect products/systems mentioned in the question using LLM.
        
        Returns:
            Tuple of (products_list, confidence_level)
        """
        result = self.detect_products(question=question)
        
        if result.products_found.lower() == 'none':
            return [], result.confidence
        
        products = [p.strip() for p in result.products_found.split(',') if p.strip()]
        return products, result.confidence
    
    def analyze_query_context(self, question: str) -> dict:
        """
        Comprehensive semantic analysis of a query.
        
        Returns:
            Dictionary with analysis results
        """
        is_generic, reasoning = self.is_query_generic(question)
        products, confidence = self.detect_mentioned_products(question)
        
        return {
            'is_generic': is_generic,
            'reasoning': reasoning,
            'mentioned_products': products,
            'detection_confidence': confidence,
            'has_specific_context': len(products) > 0 and not is_generic
        }


class RAGAwareClarificationModule(dspy.Module):
    """Enhanced module for generating clarifying questions considering available documentation."""
    
    def __init__(self):
        super().__init__()
        self.assess_with_rag = dspy.Predict(AssessQuestionWithRAG)
        self.semantic_analyzer = SemanticQueryAnalyzer()

    def forward(self, question, has_relevant_docs=False, doc_specificity=""):
        """
        Assess whether clarification is needed considering available documentation.
        
        Args:
            question: The user's question
            has_relevant_docs: Whether relevant documents were found
            doc_specificity: Description of document specificity
            
        Returns:
            Clarifying question if needed, None otherwise
        """
        assessment = self.assess_with_rag(
            question=question,
            has_relevant_docs=str(has_relevant_docs),
            doc_specificity=doc_specificity
        )

        # Parse the boolean response
        needs_clarification = assessment.needs_clarification.lower() in ['true', 'yes', '1']
        
        if needs_clarification and assessment.clarifying_question.strip():
            return assessment.clarifying_question.strip()
        
        return None

    def get_reasoning(self, question, has_relevant_docs=False, doc_specificity=""):
        """Get the reasoning behind the clarification decision."""
        assessment = self.assess_with_rag(
            question=question,
            has_relevant_docs=str(has_relevant_docs),
            doc_specificity=doc_specificity
        )
        return assessment.reasoning
    
    def analyze_with_semantics(self, question: str, has_relevant_docs: bool = False, 
                              doc_specificity: str = "") -> dict:
        """
        Combine semantic analysis with RAG-aware decision making.
        
        Returns:
            Comprehensive analysis including semantic understanding and RAG decision
        """
        # Get semantic analysis
        semantic_analysis = self.semantic_analyzer.analyze_query_context(question)
        
        # Get RAG-aware assessment
        assessment = self.assess_with_rag(
            question=question,
            has_relevant_docs=str(has_relevant_docs),
            doc_specificity=doc_specificity
        )
        
        needs_clarification = assessment.needs_clarification.lower() in ['true', 'yes', '1']
        
        return {
            **semantic_analysis,
            'needs_clarification': needs_clarification,
            'rag_reasoning': assessment.reasoning,
            'clarifying_question': assessment.clarifying_question if needs_clarification else None
        }


class DocumentRelevanceAssessor(dspy.Module):
    """Module for fine-grained assessment of document-query relevance."""
    
    def __init__(self):
        super().__init__()
        self.assess_relevance = dspy.Predict(AssessDocumentQueryRelevance)
        
    def forward(self, question: str, doc_title: str, doc_snippet: str) -> tuple[bool, str]:
        """
        Assess if a document is highly relevant to the question.
        
        Returns:
            Tuple of (is_highly_relevant, reasoning)
        """
        result = self.assess_relevance(
            question=question,
            document_title=doc_title,
            document_content_snippet=doc_snippet
        )
        is_relevant = result.is_highly_relevant.lower() in ['true', 'yes', '1']
        return is_relevant, result.reasoning


class ReplyClassifier(dspy.Module):
    """Module for classifying user replies to clarifying questions."""
    
    def __init__(self):
        super().__init__()
        self.classify = dspy.Predict(ClassifyReply)

    def forward(self, original_question, clarifying_question, user_reply):
        classification = self.classify(
            original_question=original_question,
            clarifying_question=clarifying_question,
            user_reply=user_reply
        )
        return classification.classification


class ContextAnalyzer(dspy.Module):
    """Module for analyzing conversation context and building enhanced queries."""
    
    def __init__(self):
        super().__init__()
        self.detect_dependency = dspy.Predict(DetectContextDependency)
        self.extract_topics = dspy.Predict(ExtractKeyTopics)
        self.extract_docs = dspy.Predict(ExtractDocumentReferences)
        self.build_query = dspy.Predict(BuildContextualQuery)

    def is_context_dependent(self, question):
        result = self.detect_dependency(question=question)
        return result.is_context_dependent.lower() in ['true', 'yes', '1']

    def get_key_topics(self, conversation_history):
        if not conversation_history:
            return []
        
        # Summarize recent user messages
        user_messages = []
        for i in range(max(0, len(conversation_history) - 8), len(conversation_history)):
            msg = conversation_history[i]
            if msg.get("role") == "user":
                user_messages.append(msg.get("content", ""))
        
        if not user_messages:
            return []
        
        conversation_summary = " ".join(user_messages)
        result = self.extract_topics(conversation_summary=conversation_summary)
        
        # Parse the topics
        topics = [topic.strip() for topic in result.key_topics.split() if topic.strip()]
        return topics[:5]  # Return up to 5 topics

    def get_previous_documents(self, conversation_history):
        if not conversation_history:
            return []
        
        # Get recent assistant messages
        assistant_messages = []
        for i in range(max(0, len(conversation_history) - 8), len(conversation_history)):
            msg = conversation_history[i]
            if msg.get("role") == "assistant":
                assistant_messages.append(msg.get("content", ""))
        
        if not assistant_messages:
            return []
        
        assistant_responses = " ".join(assistant_messages)
        result = self.extract_docs(assistant_responses=assistant_responses)
        
        if result.document_names.lower() == 'none':
            return []
        
        # Parse the document names
        docs = [doc.strip() for doc in result.document_names.split(',') if doc.strip()]
        return docs[:3]  # Return up to 3 documents

    def build_enhanced_query(self, original_context, current_question):
        result = self.build_query(
            original_context=original_context,
            current_question=current_question
        )
        return result.enhanced_query


class ITQuestionClassifier(dspy.Module):
    """Classify whether a question is IT-related using LLM understanding."""
    
    def __init__(self):
        super().__init__()
        self.classify_it = dspy.Predict(ClassifyITQuestion)
    
    def forward(self, question: str, has_file_attachment: bool = False) -> tuple[bool, str]:
        """
        Classify if a question is IT-related.
        
        Args:
            question: The user's question
            has_file_attachment: Whether a file was uploaded
            
        Returns:
            Tuple of (is_it_related, reasoning)
        """
        result = self.classify_it(
            question=question,
            has_file_attachment=str(has_file_attachment)
        )
        is_it = result.is_it_related.lower() in ['true', 'yes', '1']
        return is_it, result.reasoning


class TitleGenerator(dspy.Module):
    """Generate concise titles for chat conversations."""
    
    def __init__(self):
        super().__init__()
        self.generate_title = dspy.Predict(GenerateConversationTitle)
    
    def forward(self, user_question: str, ai_response: str) -> str:
        """
        Generate a title for a conversation.
        
        Args:
            user_question: The user's initial question
            ai_response: The AI's response
            
        Returns:
            A concise title for the conversation
        """
        result = self.generate_title(
            user_question=user_question,
            ai_response=ai_response
        )
        return result.title
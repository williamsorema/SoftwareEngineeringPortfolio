"""
Search result booster service for optimizing search results based on conversation context.
"""
import logging
from typing import Dict, List


logger = logging.getLogger(__name__)


class ResultBoosterService:
    """Service for boosting search results based on conversation context."""
    
    def __init__(self):
        pass
    
    def boost_search_results_with_previous_docs(self, results: Dict, 
                                              previous_docs: List[str], 
                                              question: str = "") -> Dict:
        """
        Boost search results that match previously used documents.
        
        Args:
            results: Search results to boost
            previous_docs: Previously referenced documents
            question: Current question for context
            
        Returns:
            Boosted search results
        """
        if not previous_docs or not results.get("combined_value"):
            return results
            
        logger.info(f"Boosting results for previous docs: {previous_docs}")
        
        # Determine boost strength based on question type
        question_lower = question.lower()
        boost_multiplier = self._calculate_boost_multiplier(question_lower)
        
        boosted_results = results.copy()
        combined_docs = boosted_results.get("combined_value", [])
        
        # Create a new list with boosted documents first
        boosted_docs = []
        regular_docs = []
        
        for doc in combined_docs:
            doc_name = doc.get("fileName", doc.get("file_name", ""))
            is_match = self._is_document_match(doc_name, previous_docs)
            
            if is_match:
                # Apply the boost
                original_score = doc.get("@search.score", 0)
                doc["@search.score"] = original_score * boost_multiplier
                boosted_docs.append(doc)
                logger.info(f"Boosted document: {doc_name} (score: {original_score} → {doc['@search.score']:.2f})")
            else:
                regular_docs.append(doc)
        
        # Put boosted documents first, then regular documents
        boosted_results["combined_value"] = boosted_docs + regular_docs
        
        logger.info(f"Document prioritization: {len(boosted_docs)} boosted, {len(regular_docs)} regular")
        return boosted_results
    
    def _calculate_boost_multiplier(self, question_lower: str) -> float:
        """
        Calculate the boost multiplier based on question characteristics.
        """
        try:
            # Determine boost strength based on question type
            is_step_question = any(pattern in question_lower for pattern in 
                                 ["step", "after step", "before step", "more steps"])
            is_very_generic = (len(question_lower.split()) <= 4 and 
                              any(word in question_lower for word in ["more", "details", "what", "how", "any"]))
            
            # Apply different boost levels based on context dependency strength
            if is_step_question:
                return 5.0  # 500% boost for step-related questions
            elif is_very_generic:
                return 3.0  # 300% boost for generic context-dependent questions
            else:
                return 2.0  # 200% boost for context-dependent questions
                
        except Exception as e:
            logger.error(f"Error calculating boost multiplier: {e}")
            return 2.0  # Default boost
    
    def _is_document_match(self, doc_name: str, previous_docs: List[str]) -> bool:
        """
        Check if a document name matches any of the previous documents.
        Uses flexible matching similar to the boost logic.
        """
        try:
            # Clean document name for comparison
            doc_name_clean = doc_name.lower().replace('.pdf', '').replace('_safe', '').replace('-', ' ')
            
            # Check against all previous documents
            for prev_doc in previous_docs:
                prev_doc_clean = prev_doc.lower().replace('.pdf', '').replace('_safe', '').replace('-', ' ')
                
                # Multiple matching strategies
                if (prev_doc_clean in doc_name_clean or 
                    doc_name_clean in prev_doc_clean or 
                    self._has_common_words(doc_name_clean, prev_doc_clean)):
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking document match: {e}")
            return False
    
    def _has_common_words(self, doc_name: str, prev_doc: str) -> bool:
        """
        Check if two document names have significant common words.
        """
        try:
            doc_words = set(doc_name.split())
            prev_words = set(prev_doc.split())
            
            # Find common words that are meaningful (length > 3)
            common_words = [word for word in doc_words.intersection(prev_words) if len(word) > 3]
            
            # Consider it a match if there are meaningful common words
            return len(common_words) > 0
            
        except Exception as e:
            logger.error(f"Error checking common words: {e}")
            return False


def create_result_booster() -> ResultBoosterService:
    """Factory function for creating result booster."""
    return ResultBoosterService()
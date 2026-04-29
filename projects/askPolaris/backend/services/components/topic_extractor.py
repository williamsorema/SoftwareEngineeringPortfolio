"""
Topic extraction service for analyzing conversation history and extracting key topics.
"""
import asyncio
import logging
from typing import Dict, List, Optional
import dspy
import re

from ..dspy_components.modules import ContextAnalyzer as DSPyContextAnalyzer


logger = logging.getLogger(__name__)


class TopicExtractorService:
    """Service for extracting key topics from conversation history."""
    
    def __init__(self, llm: dspy.LM):
        self.llm = llm
        self.context_analyzer = DSPyContextAnalyzer()
    
    async def extract_key_topics(self, conversation_history: List[Dict]) -> List[str]:
        """
        Extract key topics from conversation history using semantic analysis.
        
        Args:
            conversation_history: List of conversation messages
            
        Returns:
            List of key topics
        """
        try:
            # Use conversation history directly instead of keywords
            if not hasattr(dspy.settings, 'lm') or dspy.settings.lm is None:
                logger.debug("No LM configured, using conversation history analysis")
                return await self._extract_topics_from_conversation(conversation_history)
            
            with dspy.context(lm=self.llm):
                topics = await asyncio.to_thread(
                    self.context_analyzer.get_key_topics,
                    conversation_history
                )
            return topics
            
        except Exception as e:
            logger.error(f"Error extracting key topics: {e}")
            return await self._extract_topics_from_conversation(conversation_history)
    
    async def _extract_topics_from_conversation(self, conversation_history: List[Dict]) -> List[str]:
        """
        Extract topics from conversation history using semantic analysis of actual conversation content.
        This is much more robust than keyword matching.
        """
        try:
            # Get the original problem from the first user message
            original_problem = ""
            for msg in conversation_history:
                if msg.get("role") == "user":
                    original_problem = msg.get("content", "")
                    break
            
            if not original_problem:
                return []
            
            # Extract key phrases from the original problem using simple NLP
            # Focus on nouns, verbs, and technical terms
            
            # Remove common stop words and extract meaningful terms
            stop_words = {"a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "can", "cant", "wont", "dont", "doesnt", "didnt", "isnt", "arent", "wasnt", "werent", "havent", "hasnt", "hadnt", "i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them", "my", "your", "his", "her", "its", "our", "their"}
            
            # Extract words and phrases
            words = re.findall(r'\b\w+\b', original_problem.lower())
            meaningful_words = [word for word in words if word not in stop_words and len(word) > 2]
            
            # Look for technical terms, device names, and problem descriptions
            # This is more semantic than just keywords
            topics = []
            
            # Add the most important words (usually the problem description)
            if meaningful_words:
                topics.extend(meaningful_words[:5])  # Take first 5 meaningful words
            
            # Add any specific phrases that indicate the nature of the problem
            problem_lower = original_problem.lower()
            
            # Extract device types mentioned
            device_patterns = [
                r'\b(laptop|desktop|computer|pc|mac|macbook|iphone|ipad|android|tablet|phone|mobile)\b',
                r'\b(printer|scanner|monitor|keyboard|mouse|webcam|headset|speakers)\b',
                r'\b(router|modem|switch|firewall|access point|wifi|ethernet)\b'
            ]
            
            for pattern in device_patterns:
                matches = re.findall(pattern, problem_lower)
                topics.extend(matches)
            
            # Extract action/problem patterns
            action_patterns = [
                r'\b(wont|won\'t|cant|can\'t|doesnt|doesn\'t|not|no) (turn|start|boot|work|connect|print|load|open|run)\b',
                r'\b(turn on|turn off|log in|log out|sign in|sign out|reset|restart|update|install|uninstall)\b',
                r'\b(error|issue|problem|trouble|fail|crash|freeze|slow|stuck|broken)\b'
            ]
            
            for pattern in action_patterns:
                matches = re.findall(pattern, problem_lower)
                for match in matches:
                    if isinstance(match, tuple):
                        topics.extend(match)
                    else:
                        topics.append(match)
            
            # Remove duplicates and return
            unique_topics = []
            for topic in topics:
                if topic and topic not in unique_topics:
                    unique_topics.append(topic)
            
            logger.info(f"Extracted topics from conversation: {unique_topics[:5]}")
            return unique_topics[:5]  # Return top 5 most relevant topics
            
        except Exception as e:
            logger.error(f"Error in semantic topic extraction: {e}")
            return []

    def extract_key_topics_from_enhanced_query(self, enhanced_query: str) -> List[str]:
        """
        Extract key topics from the enhanced query using simple, reliable methods.
        Pattern-free approach that just extracts meaningful words.
        """
        try:
            if not enhanced_query:
                return []
            
            # Simple approach: split into words and take meaningful ones
            words = enhanced_query.split()
            meaningful_words = []
            
            for word in words:
                # Clean the word
                clean_word = ''.join(c for c in word.lower() if c.isalnum())
                
                # Take words that are long enough to be meaningful
                if len(clean_word) >= 3:
                    meaningful_words.append(clean_word)
            
            # Return the first few meaningful words as topics
            return meaningful_words[:5]
            
        except Exception as e:
            logger.error(f"Error extracting topics from enhanced query: {e}")
            return []


def create_topic_extractor(llm: dspy.LM) -> TopicExtractorService:
    """Factory function for creating topic extractor."""
    return TopicExtractorService(llm)
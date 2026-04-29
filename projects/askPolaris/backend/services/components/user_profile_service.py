"""
User profile service.
"""
import asyncio
import logging
from typing import Dict, List, Optional, Any

from ..interfaces.base import IUserProfileService
from ..components.cache_service import CachedService, ICacheService, CacheKeyBuilder, DEFAULT_CACHE_TTLS


logger = logging.getLogger(__name__)


class UserProfileService(CachedService, IUserProfileService):
    """Service for user profile and personalization."""
    
    def __init__(self, cache_service: ICacheService):
        super().__init__(cache_service)
    
    async def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """
        Get user profile data.
        
        Args:
            user_id: User identifier
            
        Returns:
            User profile data or None
        """
        try:
            cache_key = CacheKeyBuilder.user_profile_key(user_id)
            
            return await self.get_or_set(
                cache_key,
                lambda: self._fetch_user_profile_from_db(user_id),
                DEFAULT_CACHE_TTLS["user_profile"]
            )
            
        except Exception as e:
            logger.error(f"Error getting user profile: {e}")
            return None
    
    async def get_cohort_data(self, user_id: str, issue_category: Optional[str] = None) -> List[str]:
        """
        Get cohort data for personalization.
        
        Args:
            user_id: User identifier
            issue_category: Optional issue category for filtering
            
        Returns:
            List of similar user IDs
        """
        try:
            cache_key = CacheKeyBuilder.cohort_data_key(user_id, issue_category)
            
            return await self.get_or_set(
                cache_key,
                lambda: self._fetch_cohort_data_from_db(user_id, issue_category),
                DEFAULT_CACHE_TTLS["cohort_data"]
            )
            
        except Exception as e:
            logger.error(f"Error getting cohort data: {e}")
            return []
    
    async def analyze_conversation_history(self, conversation_history: List[Dict]) -> Dict:
        """
        Analyze conversation history for personalization.
        
        Args:
            conversation_history: List of conversation messages
            
        Returns:
            Analysis results
        """
        try:
            if not conversation_history:
                return {}
            
            cache_key = CacheKeyBuilder.conversation_analysis_key(conversation_history)
            
            return await self.get_or_set(
                cache_key,
                lambda: self._analyze_history(conversation_history),
                DEFAULT_CACHE_TTLS["conversation_analysis"]
            )
            
        except Exception as e:
            logger.error(f"Error analyzing conversation history: {e}")
            return {}
    
    async def _fetch_user_profile_from_db(self, user_id: str) -> Optional[Dict]:
        """Fetch user profile from database."""
        try:
            # Import here to avoid circular dependency
            from run import sql_service
            from models.user import User
            
            db = sql_service.SessionLocal()
            try:
                user = db.query(User).filter_by(UserID=user_id).first()
                if user:
                    return {
                        'UserID': user.UserID,
                        'Name': user.Name,
                        'Job_Title': user.Job_Title,
                        'Organization': user.Organization,
                        'Skills': user.Skills,
                        'Job_Experience': user.Job_Experience,
                        'Education': user.Education
                    }
                return None
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error fetching user profile from DB: {e}")
            return None
    
    async def _fetch_cohort_data_from_db(self, user_id: str, issue_category: Optional[str] = None) -> List[str]:
        """Fetch cohort data from database."""
        try:
            # Import here to avoid circular dependency
            from run import sql_service
            from models.user import User
            
            db = sql_service.SessionLocal()
            try:
                user = db.query(User).filter_by(UserID=user_id).first()
                if not user:
                    return []
                
                # Find users with similar characteristics
                similar_users = db.query(User).filter_by(
                    Organization=user.Organization,
                    Job_Title=user.Job_Title
                ).limit(5).all()
                
                # Get IDs of similar users excluding the current user
                similar_user_ids = [u.UserID for u in similar_users if u.UserID != user_id]
                
                return similar_user_ids
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error fetching cohort data from DB: {e}")
            return []
    
    def _analyze_history(self, conversation_history: List[Dict]) -> Dict:
        """Analyze conversation history synchronously."""
        try:
            # Count questions by category
            categories = {
                "network": ["wifi", "internet", "connect", "network", "router"],
                "software": ["install", "software", "program", "app", "download"],
                "hardware": ["print", "hardware", "device", "monitor", "keyboard"],
                "security": ["password", "account", "login", "credentials"]
            }
            
            category_counts = {cat: 0 for cat in categories}
            
            # Analyze user messages
            for message in conversation_history:
                if message.get("role") == "user":
                    content = message.get("content", "").lower()
                    for cat, keywords in categories.items():
                        if any(keyword in content for keyword in keywords):
                            category_counts[cat] += 1
            
            # Find primary interests based on frequency
            primary_interests = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
            
            # Calculate complexity level based on past interactions
            complexity_indicators = [
                "technical", "advanced", "code", "script", "configure", 
                "setting", "registry", "terminal", "command line"
            ]
            
            complexity_score = 0
            message_count = 0
            
            for message in conversation_history:
                if message.get("role") == "user":
                    content = message.get("content", "").lower()
                    message_count += 1
                    for indicator in complexity_indicators:
                        if indicator in content:
                            complexity_score += 1
            
            avg_complexity = complexity_score / max(message_count, 1)
            
            return {
                "primary_interests": primary_interests[:2],  # Top 2 interests
                "complexity_score": avg_complexity,
                "message_count": message_count
            }
            
        except Exception as e:
            logger.error(f"Error analyzing conversation history: {e}")
            return {}


def create_user_profile_service(cache_service: ICacheService) -> IUserProfileService:
    """Factory function for creating user profile service."""
    return UserProfileService(cache_service)
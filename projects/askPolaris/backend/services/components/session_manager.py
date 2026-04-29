"""
Session manager service.
"""
import asyncio
import logging
from typing import Optional

from ..interfaces.base import ISessionManager, ConversationState
from ..components.cache_service import CachedService, ICacheService, CacheKeyBuilder


logger = logging.getLogger(__name__)


class SessionManagerService(CachedService, ISessionManager):
    """Service for managing conversation session state."""
    
    def __init__(self, cache_service: ICacheService):
        super().__init__(cache_service)
    
    async def get_session_state(self, session_id: str) -> ConversationState:
        """
        Get current session state.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Current conversation state
        """
        try:
            # First try to get from database
            state = await self._get_state_from_db(session_id)
            if state:
                return state
            
            # Fallback to default state
            return ConversationState.AWAITING_INITIAL_PROMPT
            
        except Exception as e:
            logger.error(f"Error getting session state: {e}")
            return ConversationState.AWAITING_INITIAL_PROMPT
    
    async def update_session_state(self, session_id: str, new_state: ConversationState) -> None:
        """
        Update session state.
        
        Args:
            session_id: Session identifier
            new_state: New conversation state
        """
        try:
            await self._update_state_in_db(session_id, new_state)
            logger.info(f"Updated session {session_id} state to: {new_state}")
            
        except Exception as e:
            logger.error(f"Error updating session state: {e}")
    
    async def _get_state_from_db(self, session_id: str) -> Optional[ConversationState]:
        """Get state from database."""
        try:
            # Import here to avoid circular dependency
            from run import sql_service
            from models.chat_session import ChatSession
            
            db = sql_service.SessionLocal()
            try:
                session = db.query(ChatSession).filter_by(SessionID=session_id).first()
                if session:
                    state_str = session.State
                    # Convert string to enum
                    if state_str == "AWAITING_INITIAL_PROMPT":
                        return ConversationState.AWAITING_INITIAL_PROMPT
                    elif state_str == "AWAITING_CLARIFICATION":
                        return ConversationState.AWAITING_CLARIFICATION
                    elif state_str == "CONVERSING":
                        return ConversationState.CONVERSING
                    else:
                        return ConversationState.AWAITING_INITIAL_PROMPT
                return None
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error getting state from DB: {e}")
            return None
    
    async def _update_state_in_db(self, session_id: str, new_state: ConversationState) -> None:
        """Update state in database."""
        try:
            # Import here to avoid circular dependency
            from run import sql_service
            from models.chat_session import ChatSession
            
            db = sql_service.SessionLocal()
            try:
                result = db.query(ChatSession).filter_by(SessionID=session_id).update({
                    "State": new_state.value
                })
                db.commit()
                logger.info(f"State update successful - {result} rows affected")
            except Exception as e:
                logger.error(f"Error updating state in DB: {e}")
                db.rollback()
                raise
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error updating state in DB: {e}")
            raise


def create_session_manager(cache_service: ICacheService) -> ISessionManager:
    """Factory function for creating session manager."""
    return SessionManagerService(cache_service)
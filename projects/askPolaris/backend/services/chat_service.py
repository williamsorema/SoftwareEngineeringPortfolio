# services/chat_service.py

from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from models import ChatSession, ChatLog
from models.chat_media import ChatMedia
from run import sql_service
import json
# from services.ai_service import AIService  # Old service
from services.ai_service_v2 import get_ai_service
from services.title_generator import create_title_generator_service
from services.wizard_service import WizardService
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class ChatService:
    def __init__(self):
        self.title_generator = create_title_generator_service()
        self.wizard_service = WizardService()
        
    def save_chat_message(
        self,
        user_id: str,
        user_msg: str,
        bot_response: str,
        session_id: str = None,
        media_id: str = None
    ) -> str:
        """
        Inserts a new ChatLog row (and a new ChatSession if session_id is None).
        Returns the (new or existing) session_id.
        """
        if not user_id or not user_msg or not bot_response:
            raise ValueError("Missing required fields")

        db: Session = sql_service.SessionLocal()
        try:
            # If no session_id, create a new ChatSession first
            if not session_id:
                session_id = str(uuid4())
                new_session = ChatSession(
                    SessionID = session_id,
                    UserID    = user_id,
                    CreatedAt = datetime.now(timezone.utc),
                    Title     = None,
                    MetaJSON  = json.dumps({})
                )
                db.add(new_session)
                db.commit()            # Insert the ChatLog entry under this session_id
            new_chat = ChatLog(
                ChatID      = str(uuid4()),
                SessionID   = session_id,
                UserID      = user_id,
                UserMessage = user_msg,
                BotResponse = bot_response,
                Timestamp   = datetime.now(timezone.utc),
                MediaID     = media_id
            )
            db.add(new_chat)

            # Update the session's UpdatedAt timestamp
            db.query(ChatSession)\
                .filter(ChatSession.SessionID == session_id)\
                .update({"UpdatedAt": datetime.now(timezone.utc)})
                
            db.commit()

            return session_id

        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_user_sessions(self, user_id: str) -> list[dict]:
        """
        Returns a list of active sessions for this user (sessions with content), ordered by CreatedAt descending.
        Excludes empty sessions that have no chat logs and no meaningful wizard data.
        Each entry is a dict with SessionID, Title, CreatedAt.
        """
        db: Session = sql_service.SessionLocal()
        try:
            sessions = (
                db.query(ChatSession)
                  .filter_by(UserID=user_id)
                  .order_by(ChatSession.UpdatedAt.desc())
                  .all()
            )
            
            active_sessions = []
            for s in sessions:
                # Check if session has any chat logs
                has_log = db.query(ChatLog).filter_by(SessionID=s.SessionID).first()
                if has_log:
                    active_sessions.append(s)
                    continue
                
                # Check if session has meaningful wizard data or other content
                meta = s.meta if s.meta else {}
                has_wizard_data = bool(meta.get("wizard"))
                has_other_data = len(meta) > 0 and not (len(meta) == 1 and "wizard" in meta and not meta["wizard"])
                
                # Include session if it has wizard data or other meaningful content
                if has_wizard_data or has_other_data:
                    active_sessions.append(s)
            
            return [
                {
                    "SessionID": s.SessionID,
                    "Title":     s.Title,
                    "CreatedAt": s.CreatedAt.strftime("%Y-%m-%d %H:%M:%S"),
                    "MetaJSON": s.MetaJSON,
                    "UpdatedAt": s.UpdatedAt.strftime("%Y-%m-%d %H:%M:%S"),
                }
                for s in active_sessions
            ]
        finally:
            db.close()

    def rename_session(self, session_id: str, new_title: str, user_id: str = None) -> dict:
        """
        Rename a chat session by updating its Title field.
        Returns the updated session info.
        """
        if not new_title or not new_title.strip():
            raise ValueError("Title cannot be empty")
        
        db: Session = sql_service.SessionLocal()
        try:
            session = db.query(ChatSession).get(session_id)
            if not session:
                raise ValueError("Session not found")
            
            # Optional: Verify user owns the session
            if user_id and session.UserID != user_id:
                raise ValueError("Unauthorized to modify this session")
            
            # Update the title and timestamp
            session.Title = new_title.strip()
            session.UpdatedAt = datetime.now(timezone.utc)
            
            db.commit()
            
            return {
                "SessionID": session.SessionID,
                "Title": session.Title,
                "UpdatedAt": session.UpdatedAt.strftime("%Y-%m-%d %H:%M:%S")
            }
        
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def delete_session(self, session_id: str, user_id: Optional[str] = None) -> bool:
        """
        Delete only the chat session (does NOT delete related chat logs or media files).
        Returns True if successful.
        """
        db: Session = sql_service.SessionLocal()
        try:
            session = db.query(ChatSession).get(session_id)
            if not session:
                raise ValueError("Session not found")
            if user_id and session.UserID != user_id:
                raise ValueError("Unauthorized to delete this session")
            db.delete(session)
            db.commit()
            return True
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def create_empty_session(self, user_id: str) -> str:
        """
        Finds the most recent ChatSession for this user with no ChatLog entries AND no wizard data.
        If none exists, creates a new one. Returns the session_id.
        """
        db = sql_service.SessionLocal()
        try:
            # 1) look for an existing truly empty session
            sessions = (
                db.query(ChatSession)
                  .filter_by(UserID=user_id)
                  .order_by(ChatSession.CreatedAt.desc())
                  .all()
            )
            for s in sessions:
                # Check if session has any chat logs
                has_log = db.query(ChatLog).filter_by(SessionID=s.SessionID).first()
                if has_log:
                    continue  # Skip sessions with chat history
                
                # Check if session has any wizard data or other meaningful content
                meta = s.meta if s.meta else {}
                has_wizard_data = bool(meta.get("wizard"))
                has_other_data = len(meta) > 0 and not (len(meta) == 1 and "wizard" in meta and not meta["wizard"])
                
                # Only return session if it's truly empty (no logs, no wizard data, no other data)
                if not has_wizard_data and not has_other_data:
                    return s.SessionID

            # 2) otherwise create a fresh one
            session_id = str(uuid4())
            new_sess = ChatSession(
                SessionID = session_id,
                UserID    = user_id,
                CreatedAt = datetime.now(timezone.utc),
                Title     = None,
                MetaJSON  = json.dumps({}),
                State = "AWAITING_INITIAL_PROMPT",
                IsPendingSession = True
            )
            db.add(new_sess)
            db.commit()
            return session_id

        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_session_history(self, session_id: str) -> list[dict]:
        """
        Returns all chat messages for this session in chronological order.
        Each entry is a dict with UserMessage, BotResponse, Timestamp, and AttachedFile if applicable.
        """
        db: Session = sql_service.SessionLocal()
        try:
            logs = (
                db.query(ChatLog)
                  .filter_by(SessionID=session_id)
                  .order_by(ChatLog.Timestamp.asc())
                  .all()
            )
            
            result = []
            for m in logs:
                message_dict = {
                    "UserMessage": m.UserMessage,
                    "BotResponse": m.BotResponse,
                    "Timestamp": m.Timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "ChatID": m.ChatID,
                }
                
                # If this message has a MediaID, fetch the associated file
                if hasattr(m, 'MediaID') and m.MediaID and m.media:
                    message_dict["AttachedFile"] = {
                        "fileName": m.media.FileName,
                        "fileSize": m.media.FileSizeBytes or 0,
                        "contentType": m.media.ContentType or "application/octet-stream"
                    }
                
                result.append(message_dict)
            
            return result
        finally:
            db.close()

    def get_session_history_paginated(self, session_id: str, page: int = 0, limit: int = 20) -> dict:
        """
        Returns paginated chat messages for this session.
        For page 0: Returns the most recent messages (for initial load)
        For page > 0: Returns older messages in chronological order (for "load more")
        
        Args:
            session_id: The session ID to get messages for
            page: Page number (0-based)
            limit: Number of messages per page
            
        Returns:
            dict with:
                - messages: List of message dicts for this page
                - hasMore: Boolean indicating if there are more pages
                - totalCount: Total number of messages in the session
                - page: Current page number
        """
        if page < 0:
            page = 0
        if limit <= 0:
            limit = 20
        if limit > 100:  # Prevent excessive page sizes
            limit = 100
            
        db: Session = sql_service.SessionLocal()
        try:
            # Get total count of messages for this session
            total_count = (
                db.query(ChatLog)
                  .filter_by(SessionID=session_id)
                  .count()
            )
            
            if page == 0:
                # For the first page, get the most recent messages
                logs = (
                    db.query(ChatLog)
                      .filter_by(SessionID=session_id)
                      .order_by(ChatLog.Timestamp.desc())  # Most recent first
                      .limit(limit)
                      .all()
                )
                # Reverse to get chronological order for display
                logs = list(reversed(logs))
                has_more = total_count > limit
            else:
                # For subsequent pages, calculate offset from the end
                # Skip the messages we've already shown (limit * page messages from the end)
                offset_from_end = limit * page
                remaining_messages = total_count - offset_from_end
                
                if remaining_messages <= 0:
                    logs = []
                    has_more = False
                else:
                    # Get messages in chronological order, but skip the newest ones we've already shown
                    logs = (
                        db.query(ChatLog)
                          .filter_by(SessionID=session_id)
                          .order_by(ChatLog.Timestamp.asc())
                          .limit(min(limit, remaining_messages))
                          .offset(max(0, remaining_messages - limit))
                          .all()
                    )
                    has_more = remaining_messages > limit
            
            messages = []
            for m in logs:
                message_dict = {
                    "UserMessage": m.UserMessage,
                    "BotResponse": m.BotResponse,
                    "Timestamp": m.Timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "ChatID": m.ChatID,  # Include ChatID for potential future use
                }
                
                # If this message has a MediaID, fetch the associated file
                if hasattr(m, 'MediaID') and m.MediaID and m.media:
                    message_dict["AttachedFile"] = {
                        "fileName": m.media.FileName,
                        "fileSize": m.media.FileSizeBytes or 0,
                        "contentType": m.media.ContentType or "application/octet-stream"
                    }
                
                messages.append(message_dict)
            
            return {
                "messages": messages,
                "hasMore": has_more,
                "totalCount": total_count,
                "page": page,
                "limit": limit
            }
            
        finally:
            db.close()

    def update_session_meta(self, session_id: str, **kwargs) -> dict:
        """
        Updates the MetaJSON field on ChatSession by merging kwargs into existing meta.
        Returns the updated meta dict.
        """
        db: Session = sql_service.SessionLocal()
        try:
            sess = db.query(ChatSession).get(session_id)
            if not sess:
                raise ValueError("Session not found")

            meta = sess.meta
            meta.update(kwargs)
            sess.MetaJSON = json.dumps(meta)
            db.commit()
            return meta

        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


    def session_has_files(self, session_id: str) -> bool:
        """
        Check if a session has any uploaded files
        """
        if not session_id:
            return False
            
        db: Session = sql_service.SessionLocal()
        try:
            file_count = db.query(ChatMedia).filter_by(SessionID=session_id).count()
            return file_count > 0
        except Exception as e:
            print(f"Error checking session files: {e}")
            return False
        finally:
            db.close()

    def process_user_message(self, user_id: str, session_id: str, user_msg: str, include_files: bool = True, immediate_file_content: dict = None, mock: bool = False, stream: bool = False) -> dict:
        """
        Handles free-form user messages:
          1) Ensures a ChatSession exists (creates if needed)
          2) On first message, builds systemPrompt from wizard meta
          3) Calls AIService.ask_polaris(...)
          4) Persists user_msg + AI response via save_chat_message
          5) Returns {"sessionId", "answer", "persona", "meta"}
        """
        db: Session = sql_service.SessionLocal()
        try:
            sess = None
            if session_id:
                sess = db.query(ChatSession).get(session_id)
                print(f"🔍 [DEBUG] ChatService - Looking for existing session: {session_id}")
                if sess:
                    print(f"✅ [DEBUG] ChatService - Found existing session with state: {sess.State}")
                else:
                    print(f"❌ [DEBUG] ChatService - Session {session_id} not found in database")

            # If no existing session, create one
            if not sess:
                session_id = str(uuid4())
                print(f"🆕 [DEBUG] ChatService - Creating new session: {session_id}")
                sess = ChatSession(
                    SessionID = session_id,
                    UserID    = user_id,
                    CreatedAt = datetime.now(timezone.utc),
                    MetaJSON  = json.dumps({}),
                    State = "AWAITING_INITIAL_PROMPT",
                    IsPendingSession = True
                )
                db.add(sess)
                db.commit()
                print(f"✅ [DEBUG] ChatService - New session created with state: {sess.State}")
            
            print(f"🎯 [DEBUG] ChatService - Processing message for session {session_id} in state {sess.State}")
            print(f"💬 [DEBUG] ChatService - User message: '{user_msg}'")

            meta = sess.meta
            wiz  = meta.setdefault("wizard", {})

            # On first actual message, build and freeze systemPrompt
            if not meta.get("systemPromptBuilt"):
                context = self.wizard_service.build_context_from_wizard_meta(wiz)
                wiz["systemPrompt"]      = context
                wiz["systemPromptBuilt"] = True
                wiz["completed"]         = True
                sess.MetaJSON = json.dumps(meta)
                db.commit()
            else:
                context = wiz["systemPrompt"]

            persona_value = wiz.get("persona") or self.wizard_service.get_user_persona(user_id)
            learning_style = wiz.get("learning_style") or self.wizard_service.get_user_learning_style(user_id)            
            meta["persona"] = persona_value
            meta["learning_style"] = learning_style
            sess.MetaJSON = json.dumps(meta)
            db.commit()
            
            # ai_service = AIService()  # Old service
            ai_service = get_ai_service()  # New service

            # Get conversation history for the session and convert to OpenAI format
            chat_history = self.get_session_history(session_id)
            conversation_history = []
            
            # Convert chat history to OpenAI message format
            for entry in chat_history:
                # Add user message
                conversation_history.append({
                    "role": "user",
                    "content": entry["UserMessage"]
                })
                # Add assistant response
                conversation_history.append({
                    "role": "assistant", 
                    "content": entry["BotResponse"]
                })

            # Call the AI
            raw = ai_service.ask_polaris(
                question=user_msg,
                persona=persona_value,
                conversation_history=conversation_history,
                user_id=user_id,
                learning_style=learning_style,
                session_id=session_id,  # Always pass session_id for state machine functionality
                immediate_file_content=immediate_file_content,  # Pass immediate file content
                wizard_context=wiz,  # Pass wizard context from session meta
                mock=mock,  # Pass through mock flag
                stream=stream,  # Pass through stream flag
            )
            
            # Extract media_id from immediate_file_content if present
            media_id = None
            if immediate_file_content and "media_id" in immediate_file_content:
                media_id = immediate_file_content["media_id"]
            
            if stream:
                # For streaming responses, create an async generator that handles database saving
                async def streaming_response_with_db_save():
                    full_response = ""
                    # Handle both coroutine and generator cases
                    if hasattr(raw, '__aiter__'):
                        # It's an async iterator
                        async for chunk in raw:
                            full_response += chunk
                            yield chunk
                    elif hasattr(raw, '__iter__'):
                        # It's a regular iterator
                        for chunk in raw:
                            full_response += chunk
                            yield chunk
                    else:
                        # It's a coroutine, await it to get the generator
                        stream_generator = await raw
                        if hasattr(stream_generator, '__aiter__'):
                            async for chunk in stream_generator:
                                full_response += chunk
                                yield chunk
                        elif hasattr(stream_generator, '__iter__'):
                            for chunk in stream_generator:
                                full_response += chunk
                                yield chunk
                    
                    # After streaming is complete, save to database
                    self.save_chat_message(
                        user_id=user_id,
                        user_msg=user_msg,
                        bot_response=full_response,
                        session_id=session_id,
                        media_id=media_id
                    )
                    
                    # Generate title for new sessions (only for first message)
                    self._generate_title_if_needed(session_id, user_msg, full_response)
                
                return {
                    "sessionId": session_id,
                    "answer": streaming_response_with_db_save(),
                    "persona": persona_value,
                    "meta": meta
                }
            else:
                # For non-streaming responses, handle as before
                answer = str(raw) if raw is not None else ""            
                
                # Persist this exchange
                session_id = self.save_chat_message(
                    user_id=user_id,
                    user_msg=user_msg,
                    bot_response=answer,
                    session_id=session_id,
                    media_id=media_id
                )
                
                # Generate title for new sessions (only for first message)
                self._generate_title_if_needed(session_id, user_msg, answer)

                return {
                    "sessionId": session_id,
                    "answer": answer,
                    "persona": persona_value,
                    "meta": meta
                }

        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    
    def _generate_title_if_needed(self, session_id: str, user_msg: str, bot_response: str):
        """
        Generate a title for the session if it's the first message and no title exists.
        
        Args:
            session_id: The session ID
            user_msg: The user's message
            bot_response: The bot's response
        """
        try:
            db: Session = sql_service.SessionLocal()
            try:
                # Check if this session needs a title
                session = db.query(ChatSession).get(session_id)
                if not session:
                    logger.warning(f"Session {session_id} not found for title generation")
                    return
                
                # Only generate title if:
                # 1. Session has no title yet (or has default "New Chat")
                # 2. This is likely the first real conversation
                if session.Title and session.Title != "New Chat":
                    logger.debug(f"Session {session_id} already has title: {session.Title}")
                    return
                
                # Check if this is the first chat message in the session
                chat_count = db.query(ChatLog).filter_by(SessionID=session_id).count()
                if chat_count > 1:
                    logger.debug(f"Session {session_id} has {chat_count} messages, skipping title generation")
                    return
                
                # Generate the title
                logger.info(f"Generating title for session {session_id}")
                title = self.title_generator.generate_title(user_msg, bot_response)
                
                if title:
                    # Update the session title
                    session.Title = title
                    session.UpdatedAt = datetime.now(timezone.utc)
                    db.commit()
                    logger.info(f"Updated session {session_id} with title: '{title}'")
                else:
                    logger.warning(f"Failed to generate title for session {session_id}")
                    
            except Exception as e:
                logger.error(f"Error in title generation for session {session_id}: {e}")
                db.rollback()
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error accessing database for title generation: {e}")


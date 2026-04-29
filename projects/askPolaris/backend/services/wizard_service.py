# services/wizard_service.py

from uuid import uuid4
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from models import ChatSession, ComfortLevel
from run import sql_service
import json
import logging

logger = logging.getLogger(__name__)

class WizardService:
    def __init__(self):
        pass

    def select_choice(self, user_id: str, key: str, value: str, session_id: str = None) -> dict:
        """
        Record a wizard selection (intent, category, type, persona) and return
        {"sessionId": ..., "nextKey": ...}.
        If session_id is provided, update that session. Otherwise, use the old logic.
        """
        db: Session = sql_service.SessionLocal()
        try:
            open_sess = None
            if session_id:
                open_sess = db.query(ChatSession).get(session_id)
                if not open_sess:
                    raise ValueError("Session not found")
                meta = open_sess.meta
                wiz  = meta.setdefault("wizard", {})
                wiz[key]     = value
                wiz["stage"] = key
                meta["wizard"] = wiz
                open_sess.MetaJSON = json.dumps(meta)
                db.query(ChatSession)\
                    .filter(ChatSession.SessionID == open_sess.SessionID)\
                    .update({"UpdatedAt": datetime.now(timezone.utc)})
                db.commit()
            else:
                # 1) Grab all sessions for user, newest-first
                sessions = (
                    db.query(ChatSession)
                      .filter_by(UserID=user_id)
                      .order_by(ChatSession.CreatedAt.desc())
                      .all()
                )

                for s in sessions:
                    if "wizard" in s.meta:
                        open_sess = s
                        break

                # 2) If no existing wizard session, create one (first key must be "intent")
                if not open_sess:
                    if key != "intent":
                        raise ValueError("First wizard choice must be 'intent'")
                    wiz = {"stage": "intent", "intent": value}
                    meta = {"wizard": wiz}

                    open_sess = ChatSession(
                        SessionID = str(uuid4()),
                        UserID    = user_id,
                        CreatedAt = datetime.now(timezone.utc),
                        UpdatedAt = datetime.now(timezone.utc),
                        MetaJSON  = json.dumps(meta),
                        Title     = None,
                        State = "AWAITING_INITIAL_PROMPT",
                        IsPendingSession = True
                    )
                    db.add(open_sess)
                    db.commit()
                else:
                    meta = open_sess.meta
                    wiz  = meta.setdefault("wizard", {})
                    wiz[key]     = value
                    wiz["stage"] = key
                    meta["wizard"] = wiz
                    open_sess.MetaJSON = json.dumps(meta)
                    db.query(ChatSession)\
                        .filter(ChatSession.SessionID == open_sess.SessionID)\
                        .update({"UpdatedAt": datetime.now(timezone.utc)})
                    db.commit()

            # 3) Determine nextKey
            wiz = open_sess.meta["wizard"]
            next_key = self._determine_next_wizard_key(key, value, wiz)

            return {"sessionId": open_sess.SessionID, "nextKey": next_key}

        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_wizard_selections(self, session_id: str) -> dict:
        """
        Retrieve wizard selections from the MetaJSON field for a given session.
        Returns the wizard selections as a dictionary.
        """
        db: Session = sql_service.SessionLocal()
        try:
            session = db.query(ChatSession).get(session_id)
            if not session:
                raise ValueError("Session not found")
            
            meta = session.meta if session.meta else {}
            wizard_selections = meta.get("wizard", {})
            
            return wizard_selections
        finally:
            db.close()

    def build_context_from_wizard_meta(self, wizard: dict) -> str:
        """
        Turn wizard dict into:
          "Intent: X\nCategory: Y\nType: Z\nPersona: ..."
        """
        lines = []
        for key in ("intent", "category", "type", "persona"):
            if key in wizard:
                lines.append(f"{key.capitalize()}: {wizard[key]}")
        return "\n".join(lines)

    def get_user_persona(self, user_id: str) -> str:
        """
        Look up ComfortLevel.IT_knowledge_level and normalize to
        'beginner', 'intermediate', or 'advanced'. Defaults to 'beginner'.
        """
        db: Session = sql_service.SessionLocal()
        try:
            row = (
                db.query(ComfortLevel)
                  .filter_by(UserID=user_id)
                  .first()
            )
            if not row or not row.IT_knowledge_level:
                return "beginner"

            lvl = row.IT_knowledge_level.lower()
            if "beginner" in lvl:
                return "beginner"
            if "intermediate" in lvl:
                return "intermediate"
            return "advanced"
        finally:
            db.close()

    def get_user_learning_style(self, user_id: str) -> str:
        """
        Look up ComfortLevel.Learning_Styles. Return string or None if not set.
        """
        db: Session = sql_service.SessionLocal()
        try:
            row = (
                db.query(ComfortLevel)
                  .filter_by(UserID=user_id)
                  .first()
            )
            if not row or not row.Learning_Styles:
                return None
            return row.Learning_Styles
        finally:
            db.close()

    def _determine_next_wizard_key(self, current_key: str, current_value: str, wizard_data: dict) -> str:
        """
        Determine the next key in the wizard flow based on current selection.
        
        Args:
            current_key: The key that was just selected
            current_value: The value that was just selected
            wizard_data: The current wizard data
            
        Returns:
            The next key to collect, or None if wizard is complete
        """
        if current_key == "intent" and current_value != "help_it_issue":
            return None
        elif wizard_data.get("intent") == "help_it_issue":
            if "category" not in wizard_data:
                return "category"
            elif "type" not in wizard_data:
                return "type"
        
        return None

    def is_wizard_complete(self, wizard_data: dict) -> bool:
        """
        Check if the wizard flow is complete.
        
        Args:
            wizard_data: The wizard data dictionary
            
        Returns:
            True if wizard is complete, False otherwise
        """
        intent = wizard_data.get("intent")
        
        if intent != "help_it_issue":
            # For non-IT issues, wizard is complete after intent selection
            return "intent" in wizard_data
        
        # For IT issues, need intent, category, and type
        required_keys = ["intent", "category", "type"]
        return all(key in wizard_data for key in required_keys)

    def get_wizard_stage(self, session_id: str) -> str:
        """
        Get the current wizard stage for a session.
        
        Args:
            session_id: The session ID
            
        Returns:
            The current wizard stage or None if no wizard data
        """
        wizard_data = self.get_wizard_selections(session_id)
        return wizard_data.get("stage")

    def reset_wizard(self, session_id: str) -> bool:
        """
        Reset wizard data for a session.
        
        Args:
            session_id: The session ID
            
        Returns:
            True if successful, False otherwise
        """
        db: Session = sql_service.SessionLocal()
        try:
            session = db.query(ChatSession).get(session_id)
            if not session:
                raise ValueError("Session not found")
            
            meta = session.meta if session.meta else {}
            if "wizard" in meta:
                del meta["wizard"]
                session.MetaJSON = json.dumps(meta)
                session.UpdatedAt = datetime.now(timezone.utc)
                db.commit()
                return True
            
            return False
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from clients.azure_sql import Base
import json

class ChatSession(Base):
    __tablename__ = "ChatSessionTable"

    SessionID = Column(String(255), primary_key=True)
    UserID = Column(String(255), ForeignKey("ProfilesTable.UserID"), nullable=False)
    Title = Column(String(255), default="New Chat")
    CreatedAt = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    # Scratch-pad for wizard selections (intent, category, type, …)
    MetaJSON = Column(JSON, nullable=True, server_default='{}')
    UpdatedAt = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    State = Column(String(50), default="AWAITING_INITIAL_PROMPT", nullable=False)     
    IsPendingSession = Column(Boolean, default=True, nullable=False)

    # foreign keys
    # updated from UserProfile to User to match the actual ORM class name - alex l
    user = relationship("User", backref="chat_sessions")
    # Changed from backref to back_populates to explicitly pair w ChatLog.session + avoid naming collisions
    # otherwise there is a conflict with ChatLog.session - alex l
    # messages = relationship("ChatLog", backref="session", cascade="all, delete-orphan")
    messages = relationship("ChatLog", back_populates="session", cascade="all, delete-orphan")
    
    @property
    def meta(self) -> dict:
        return json.loads(self.MetaJSON or "{}")
    
    @meta.setter
    def meta(self, value: dict):
        self.MetaJSON = value

    def __repr__(self):
        return (
            f"<ChatSession(SessionID='{self.SessionID}', UserID='{self.UserID}', "
            f"Title='{self.Title}', CreatedAt='{self.CreatedAt}', MetaJSON='{self.MetaJSON}', "
            f"State='{self.State}', IsPendingSession='{self.IsPendingSession}')>"
        )

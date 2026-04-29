from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from clients.azure_sql import Base

class ChatLog(Base):
    __tablename__ = "ChatLogTable"

    ChatID = Column(String(255), primary_key=True)
    SessionID = Column(String(255), ForeignKey("ChatSessionTable.SessionID"), nullable=False)
    UserID = Column(String(255), ForeignKey("ProfilesTable.UserID"), nullable=False)

    UserMessage = Column(Text, nullable=False)
    BotResponse = Column(Text, nullable=False)

    Timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    MediaID = Column(String(255), ForeignKey("ChatMedia.MediaID"), nullable=True)

    # foreign keys
    
    # using backref will cause collision with ChatSession.messages
    # Changed from backref to back_populates to establish an explicit two-way relationship without it being bidirectional
    # otherwise there is a conflict with ChatSession.messages - alex l
    # session = relationship("ChatSession", backref="messages")
    session  = relationship("ChatSession", back_populates="messages")
    user = relationship("User", backref="chat_logs")
    media = relationship("ChatMedia", foreign_keys=[MediaID])

    def __repr__(self):
        return (
            f"<ChatLog(ChatID='{self.ChatID}', UserID='{self.UserID}', "
            f"SessionID='{self.SessionID}', Timestamp='{self.Timestamp}')>"
        )

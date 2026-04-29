from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from clients.azure_sql import Base

class ChatMedia(Base):
    __tablename__ = 'ChatMedia'

    MediaID = Column(String(255), primary_key=True)
    SessionID = Column(String(100), nullable=True)
    MessageIndex = Column(Integer, nullable=True)
    BlobPath = Column(String(500), nullable=True)
    FileName = Column(String(255), nullable=True)
    ContentType = Column(String(255), nullable=True)
    UploadedAt = Column(DateTime, nullable=True, server_default=func.getutcdate())
    State = Column(String(50), nullable=True)
    FileSizeBytes = Column(Integer, nullable=True)
    EmbeddingId = Column(String(255), nullable=True)
    UserQuestion = Column(String(10000), nullable=True)

    def __repr__(self):
        return f"<ChatMedia(MediaID='{self.MediaID}', SessionID='{self.SessionID}', MessageIndex={self.MessageIndex}, FileName='{self.FileName}', State='{self.State}')>"
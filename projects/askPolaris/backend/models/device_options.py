from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from clients.azure_sql import Base

class DeviceOptions(Base):
    __tablename__ = "DeviceOption"

    DeviceID    = Column(Integer, primary_key=True, autoincrement=True)
    Category    = Column(String(30),  nullable=False)
    DisplayName = Column(String(100), nullable=False)
    DisplayOrder= Column(Integer, nullable=False, default=100)
    IsActive    = Column(Boolean, nullable=False, default=True)
    CreatedAt   = Column(DateTime(timezone=True), server_default=func.sysutcdatetime())

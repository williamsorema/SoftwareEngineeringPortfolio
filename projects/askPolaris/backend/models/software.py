from sqlalchemy import Column, Integer, String, Boolean, DateTime
from clients.azure_sql import Base

class Software(Base):
    __tablename__ = "SoftwareOption"

    SoftwareID = Column(Integer, primary_key=True, autoincrement=True)
    Name = Column(String)
    VersionLabel = Column(String)
    Vendor = Column(String)
    DisplayOrder = Column(Integer)
    IsActive = Column(Boolean)
    CreatedAt = Column(DateTime)

    def __repr__(self):
        return f"<Software(SoftwareID='{self.SoftwareID}', Name='{self.Name}', Version='{self.VersionLabel}')>"

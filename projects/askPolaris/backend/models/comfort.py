from sqlalchemy import Column, String, ForeignKey, Integer
from sqlalchemy.orm import relationship
from clients.azure_sql import Base
from datetime import datetime

class ComfortLevel(Base):
    __tablename__ = "ComfortLevelTable"

    ComfID = Column(Integer, primary_key=True, autoincrement=True)
    UserID = Column(String(255), ForeignKey("ProfilesTable.UserID"))
    UserName = Column(String(255))
    
    IT_knowledge_level = Column(String(255))
    Comfort_Troubleshooting = Column(String(255))
    IT_areas_self_confident = Column(String(255))
    Frequency_of_requiring_IT_support = Column(String(255))
    Self_Resolution = Column(String(255))
    Typical_Support_Needs = Column(String(255))
    Service_preference = Column(String(255))
    Learning_Styles = Column(String(255))
    
    
    user = relationship("User", backref="comfort_levels")
    
    def to_dict(self):
        result = {}
        for c in self.__table__.columns:
            value = getattr(self, c.name)
            if isinstance(value, datetime):
                result[c.name] = value.isoformat()
            else:
                result[c.name] = value
        return result

    def __repr__(self):
        return (
            f"<ComfortLevel(ComfID='{self.ComfID}', UserID='{self.UserID}', "
            f"Knowledge='{self.IT_knowledge_level}', Self_Resolution='{self.Self_Resolution}')>"
        )


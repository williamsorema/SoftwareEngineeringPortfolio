from clients.azure_sql import Base
from sqlalchemy import Column, String

# User model for Sqlalchemy ORM
class User(Base):
    __tablename__ = "ProfilesTable"
    
    UserID = Column(String(255), nullable=False, primary_key=True)
    Personnel_Type = Column(String(255), nullable=False)  
    Rank_Grade = Column(String(255), nullable=False)      
    Email = Column(String(255), nullable=False)
    Name = Column(String(255), nullable=False)
    Job_Title = Column(String(255), nullable=False)
    Organization = Column(String(255), nullable=False)
    Duty_Location = Column(String(255), nullable=False)
    Professional_Summary = Column(String(255))
    Job_Experience = Column(String)
    Education = Column(String(255))
    Licenses_Certifications = Column(String(255))
    Skills = Column(String(255))
    Awards_Recognition = Column(String(255))
    User_Interest = Column(String(255))
    Profile_Picture_URL = Column(String(500), nullable=False)


    def __repr__(self):
        return f"<this person is: (UserID='{self.UserID}', Name='{self.Name}', Email='{self.Email}')>"
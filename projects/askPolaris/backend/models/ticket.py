from clients.azure_sql import Base
from sqlalchemy.orm import relationship
from sqlalchemy import Column, String, ForeignKey, DateTime

class Ticket(Base):
    __tablename__ = "TicketsTable"

    TicketNum = Column(String(255), primary_key=True)
    UserID = Column(String(255), ForeignKey("ProfilesTable.UserID"))

    UserName = Column(String(255))
    TixSubject = Column(String(255))
    TixDescription = Column(String(255))
    Resolution_Doc = Column(String(255))
    TixStatus = Column(String(255))
    Tech_Name = Column(String(255))
    Ticket_Open = Column(DateTime)
    Ticket_Close = Column(DateTime)

    user = relationship("User", backref="ticket")

    def __repr__(self):
        return f"<Ticket(TicketNum='{self.TicketNum}', UserID='{self.UserID}', Subject='{self.TixSubject}')>"


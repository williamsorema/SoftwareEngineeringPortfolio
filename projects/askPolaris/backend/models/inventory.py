from sqlalchemy import Column, String, ForeignKey, Integer, DateTime, Boolean, func
from sqlalchemy.orm import relationship
from clients.azure_sql import Base

# # OLD INVENTORY MODEL - COMMENTED OUT
# class Inventory(Base):
#     __tablename__ = "InventoryTable"

#     InventoryID = Column(String(255), primary_key=True)
#     UserID = Column(String(255), ForeignKey("ProfilesTable.UserID"))

#     UserName = Column(String(255))
#     Job_Title = Column(String(255))
#     Organization = Column(String(255))
#     Duty_Location = Column(String(255))

#     Laptop = Column(String(255))
#     Laptop_Serial = Column(String(255))

#     iPad_Pro = Column(String(255))
#     iPad_Serial = Column(String(255))

#     IPhone = Column(String(255))
#     IPhone_Serial = Column(String(255))

#     MiFi = Column(String(255))
#     Accessories = Column(String(255))

#     user = relationship("User", backref="inventory")

#     def __repr__(self):
#         return f"<Inventory(InventoryID='{self.InventoryID}', UserID='{self.UserID}', Laptop='{self.Laptop}')>"


# NEW INVENTORY MODEL (using UserInventory table structure)
class Inventory(Base):
    __tablename__ = "UserInventory"

    UserInventoryID = Column(Integer, primary_key=True, autoincrement=True)
    UserID = Column(String(255), ForeignKey("ProfilesTable.UserID"), nullable=False)
    DeviceID = Column(Integer, ForeignKey("DeviceOption.DeviceID"), nullable=False)
    SerialNumber = Column(String(255), nullable=True)
    AssignedDate = Column(DateTime, nullable=False, default=func.sysutcdatetime())
    IsActive = Column(Boolean, nullable=False, default=True)
    Notes = Column(String(500), nullable=True)

    # Relationships
    user = relationship("User", backref="user_inventory")
    device = relationship("DeviceOptions", backref="user_assignments")

    def __repr__(self):
        return f"<Inventory(UserInventoryID={self.UserInventoryID}, UserID='{self.UserID}', DeviceID={self.DeviceID}, IsActive={self.IsActive})>"

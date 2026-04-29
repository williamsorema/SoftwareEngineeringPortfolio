from sqlalchemy.orm import Session
from sqlalchemy import select
from models.device_options import DeviceOptions
from models import User, Inventory
from config import engine
from uuid import uuid4
import re

class DeviceService:
    def __init__(self):
        self.engine = engine

    def get_all_active_devices(self):
        """
        Returns all active device options, ordered by DisplayOrder.
        """
        with Session(self.engine) as session:
            devices = (
                session.query(DeviceOptions)
                       .filter(DeviceOptions.IsActive == True)
                       .order_by(DeviceOptions.DisplayOrder)
                       .all()
            )

            return [
                {
                    "deviceId": d.DeviceID,
                    "category": d.Category,
                    "displayName": d.DisplayName,
                    "displayOrder": d.DisplayOrder
                }
                for d in devices
            ]

    def get_active_devices_by_category(self, category):
        """
        Returns active devices for a given category (e.g., Laptop, Mobile, Printer)
        """
        with Session(self.engine) as session:
            devices = (
                session.query(DeviceOptions)
                    .filter(DeviceOptions.IsActive == True)
                    .filter(DeviceOptions.Category == category)
                    .order_by(DeviceOptions.DisplayOrder)
                    .all()
            )

            return [
                {
                    "deviceId": d.DeviceID,
                    "displayName": d.DisplayName,
                    "category": d.Category,
                    "displayOrder": d.DisplayOrder
                }
                for d in devices
            ]
            
    def assign_device_to_user(self, user_id, selected_devices):
        """
        Assigns devices to a user using the new Inventory table structure.
        Each device gets its own row in the table.
        
        Args:
            user_id: The ID of the user to assign devices to
            selected_devices: List of device assignments, each containing:
                - deviceId: The DeviceID from DeviceOptions table
                - serialNumber: Optional serial number
                - notes: Optional notes
        
        Expected format:
        [
            {"deviceId": 1, "serialNumber": "ABC123", "notes": "Primary laptop"},
            {"deviceId": 5, "serialNumber": "XYZ789", "notes": "Work phone"}
        ]
        """
        with Session(self.engine) as session:
            user = session.query(User).filter_by(UserID=user_id).first()
            if not user:
                raise ValueError(f"User with ID {user_id} not found")

            # Deactivate all existing devices for this user
            session.query(Inventory).filter_by(UserID=user_id, IsActive=True).update(
                {"IsActive": False}
            )

            # Add new device assignments
            added_devices = []
            for device_assignment in selected_devices:
                device_id = device_assignment.get("deviceId")
                serial_number = device_assignment.get("serialNumber")
                notes = device_assignment.get("notes")
                
                # Verify device exists
                device = session.query(DeviceOptions).filter_by(DeviceID=device_id).first()
                if not device:
                    raise ValueError(f"Device with ID {device_id} not found")
                
                # Create new inventory entry
                inventory = Inventory(
                    UserID=user_id,
                    DeviceID=device_id,
                    SerialNumber=serial_number,
                    Notes=notes,
                    IsActive=True
                )
                
                session.add(inventory)
                added_devices.append({
                    "deviceId": device_id,
                    "deviceName": device.DisplayName,
                    "category": device.Category,
                    "serialNumber": serial_number,
                    "notes": notes
                })

            session.commit()
            return {
                "UserID": user_id,
                "DevicesAdded": added_devices
            }
            
    def update_user_devices(self, user_id, updated_devices):
        """
        Updates user devices. Can update serial numbers, notes, or active status.
        
        Args:
            user_id: The user ID
            updated_devices: List of device updates, each containing:
                - userInventoryId: The specific Inventory record to update
                - serialNumber: Optional updated serial number
                - notes: Optional updated notes
                - isActive: Optional active status
        """
        with Session(self.engine) as session:
            updated_records = []
            
            for update in updated_devices:
                user_inventory_id = update.get("userInventoryId")
                if not user_inventory_id:
                    continue
                    
                inventory = session.query(Inventory).filter_by(
                    UserInventoryID=user_inventory_id,
                    UserID=user_id
                ).first()
                
                if not inventory:
                    continue
                
                # Update fields if provided
                if "serialNumber" in update:
                    inventory.SerialNumber = update["serialNumber"]
                if "notes" in update:
                    inventory.Notes = update["notes"]
                if "isActive" in update:
                    inventory.IsActive = update["isActive"]
                
                updated_records.append({
                    "userInventoryId": user_inventory_id,
                    "deviceId": inventory.DeviceID,
                    "updated": {k: v for k, v in update.items() if k != "userInventoryId"}
                })

            session.commit()
            return {"UserID": user_id, "UpdatedRecords": updated_records}

    
    def get_user_devices(self, session, user_id: str):
        """
        Retrieves all active devices currently assigned to a user.
        Returns detailed information about each device assignment.
        """
        # Query active user inventory with device details
        result = (
            session.query(Inventory, DeviceOptions)
            .join(DeviceOptions, Inventory.DeviceID == DeviceOptions.DeviceID)
            .filter(Inventory.UserID == user_id)
            .filter(Inventory.IsActive == True)
            .order_by(DeviceOptions.Category, DeviceOptions.DisplayOrder)
            .all()
        )
        
        devices = []
        accessories = []
        
        for inventory, device in result:
            device_info = {
                "userInventoryId": inventory.UserInventoryID,
                "deviceId": device.DeviceID,
                "category": device.Category,
                "displayName": device.DisplayName,
                "serialNumber": inventory.SerialNumber,
                "assignedDate": inventory.AssignedDate.isoformat() if inventory.AssignedDate else None,
                "notes": inventory.Notes
            }
            
            # Separate accessories from devices based on category
            if device.Category.lower() == "accessories":
                accessories.append(device_info)
            else:
                devices.append(device_info)
        
        return {
            "devices": devices,
            "accessories": accessories
        }
    
    def add_device_to_user(self, user_id: str, device_id: int, serial_number: str = None, notes: str = None):
        """
        Adds a single device to a user's inventory.
        """
        with Session(self.engine) as session:
            # Verify user exists
            user = session.query(User).filter_by(UserID=user_id).first()
            if not user:
                raise ValueError(f"User with ID {user_id} not found")
                
            # Verify device exists
            device = session.query(DeviceOptions).filter_by(DeviceID=device_id).first()
            if not device:
                raise ValueError(f"Device with ID {device_id} not found")
            
            # Create new inventory entry
            inventory = Inventory(
                UserID=user_id,
                DeviceID=device_id,
                SerialNumber=serial_number,
                Notes=notes,
                IsActive=True
            )
            
            session.add(inventory)
            session.commit()
            
            return {
                "userInventoryId": inventory.UserInventoryID,
                "deviceId": device_id,
                "deviceName": device.DisplayName,
                "category": device.Category,
                "serialNumber": serial_number,
                "notes": notes
            }
    
    def remove_device_from_user(self, user_id: str, user_inventory_id: int):
        """
        Removes (deactivates) a device from a user's inventory.
        """
        with Session(self.engine) as session:
            inventory = session.query(Inventory).filter_by(
                UserInventoryID=user_inventory_id,
                UserID=user_id
            ).first()
            
            if not inventory:
                raise ValueError(f"No active device assignment found")
            
            inventory.IsActive = False
            session.commit()
            
            return {
                "userInventoryId": user_inventory_id,
                "removed": True
            }






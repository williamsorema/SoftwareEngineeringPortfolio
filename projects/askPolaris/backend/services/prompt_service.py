# prompt_service.py
from sqlalchemy.orm import Session
from models.prompt import PromptCategory, PromptSubcategory
from models.inventory import Inventory
from datetime import datetime
from config import engine

class PromptService:

    def __init__(self, db_session=None):
        self.db_session = db_session

    @staticmethod
    def fetch_intents() -> list[str]:
        """Return the static list of top-level intents."""
        return PromptService.INTENTS

    def fetch_category_by_id(self, category_id: int):
        if not self.db_session:
            raise ValueError("Database session not set")

        category = self.db_session.query(PromptCategory).filter_by(CategoryID=category_id).first()
        if not category:
            return None

        return {
            "CategoryID": category.CategoryID,
            "Name": category.Name,
            "DisplayOrder": category.DisplayOrder
        }


    def fetch_subcategories_for_category(self, category_id: int):
        if not self.db_session:
            raise ValueError("Database session not set")
        
        subcategories = (
            self.db_session.query(PromptSubcategory)
            .filter_by(CategoryID=category_id)
            .order_by(PromptSubcategory.DisplayOrder)
            .all()
        )
        return [
            {
                "SubcategoryID": s.SubcategoryID,
                "Name": s.Name,
                "DisplayOrder": s.DisplayOrder
            } for s in subcategories
        ]


    def handle_hardware_prompt(self, user_id: str):
        if not self.db_session:
            raise ValueError("Database session not provided")
            
        devices = self.db_session.query(Inventory).filter_by(UserID=user_id).all()
        if not devices:
            return {"message": "Prompt submitted. No devices found for user."}, 201

        inv = devices[0]
        device_fields = ["Laptop", "iPad_Pro", "IPhone", "MiFi"]
        device_names = []

        for field in device_fields:
            value = getattr(inv, field, "").strip()
            value_lower = value.lower()
            if value_lower and value_lower not in ["no", "nan"]:
                label = field.replace("_", " ")
                if value_lower == "yes":
                    device_names.append(label)
                else:
                    device_names.append(f"{label} ({value})")

        return {
            "message": "Which device are you having issues with?",
            "options": device_names
        }, 201

    def handle_accessory_prompt(self, user_id: str):
        if not self.db_session:
            raise ValueError("Database session not provided")
            
        devices = self.db_session.query(Inventory).filter_by(UserID=user_id).all()
        if not devices:
            return {"message": "Prompt submitted. No accessories found for user."}, 201

        inv = devices[0]
        accessories_raw = getattr(inv, "Accessories", "").strip()

        if not accessories_raw or accessories_raw.lower() in ["no", "nan"]:
            return {"message": "Prompt submitted. No accessories registered."}, 201

        accessories_list = [item.strip() for item in accessories_raw.split(",") if item.strip()]

        return {
            "message": "Which accessory are you having issues with?",
            "options": accessories_list
        }, 201

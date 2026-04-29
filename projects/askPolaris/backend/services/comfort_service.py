from sqlalchemy.orm import Session
from models.comfort import ComfortLevel
from datetime import datetime

class ComfortService:
    REQUIRED_FIELDS = [
        "UserID",
        "UserName",
        "IT_knowledge_level",
        "Comfort_Troubleshooting",
        "IT_areas_self_confident",
        "Frequency_of_requiring_IT_support",
        "Typical_Support_Needs",
        "Service_preference",
        "Learning_Styles",
        "Self_Resolution"
    ]

    def __init__(self, db_session=None):
        self.db_session = db_session

    def save_comfort_assessment(self, data: dict):
        # Check for any missing required fields
        missing = [field for field in self.REQUIRED_FIELDS if field not in data]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")

        new_entry = ComfortLevel(
            UserID=data["UserID"],
            UserName=data["UserName"],
            IT_knowledge_level=data["IT_knowledge_level"],
            Comfort_Troubleshooting=data["Comfort_Troubleshooting"],
            IT_areas_self_confident=data["IT_areas_self_confident"],
            Frequency_of_requiring_IT_support=data["Frequency_of_requiring_IT_support"],
            Typical_Support_Needs=data["Typical_Support_Needs"],
            Service_preference=data["Service_preference"],
            Learning_Styles=data["Learning_Styles"],
            Self_Resolution=data["Self_Resolution"]
            # ComfID should be auto-incremented by the DB
        )

        self.db_session.add(new_entry)
        self.db_session.commit()
        return new_entry

    def get_comfort_assessment(self, user_id: str):
        return self.db_session.query(ComfortLevel).filter_by(UserID=user_id).first()


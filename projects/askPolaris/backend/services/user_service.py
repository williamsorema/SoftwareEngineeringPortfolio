from sqlalchemy import text
import re
from models.user import User

class UserService:
    def __init__(self, db_session=None):
        self.db_session = db_session

    def generate_next_user_id(self, prefix: str = "SF") -> str:
        result = self.db_session.execute(text("""
            SELECT TOP 1 UserID
            FROM ProfilesTable
            WHERE UserID LIKE :prefix
            ORDER BY UserID DESC
        """), {"prefix": f"{prefix}%"})

        row = result.fetchone()
        if not row:
            return f"{prefix}001"

        last_id = row[0]
        match = re.search(r"(\d+)$", last_id)
        if match:
            next_num = int(match.group(1)) + 1
            return f"{prefix}{next_num:03d}"
        else:
            raise ValueError(f"Could not extract numeric part from UserID: {last_id}")

    def get_user_by_id_and_name(self, user_id: str, name: str):
        """Get user by ID and name for login verification"""
        return self.db_session.query(User).filter_by(UserID=user_id, Name=name).first()

    def get_user_by_id(self, user_id: str):
        """Get user by ID"""
        return self.db_session.query(User).filter_by(UserID=user_id).first()

    def get_user_by_email(self, email: str):
        """Get user by email"""
        return self.db_session.query(User).filter_by(Email=email).first()

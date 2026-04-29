# services/ticket_service.py
from sqlalchemy import desc
from clients.azure_sql import AzureSQLClient
from models.chat_log import ChatLog

# TODO: modify get_last_user_messages() to work within a specific SessionID

class TicketService(AzureSQLClient):
    def __init__(self, connection_string=None):
        super().__init__(connection_string)

    def get_last_user_messages(self, session, session_id: str, limit: int = 5) -> list[str]:
        recent = (
            session.query(ChatLog)
                .filter(
                    ChatLog.SessionID == session_id,
                    ChatLog.UserMessage.isnot(None),
                    ChatLog.UserMessage != ''
                )
                .order_by(desc(ChatLog.Timestamp))
                .limit(limit)
                .all()
        )
        return [log.UserMessage for log in reversed(recent)]

    def generate_next_ticket_num(self, db_session, prefix: str = "SFHD-") -> str:
        from sqlalchemy import text
        import re

        result = db_session.execute(text("""
            SELECT TOP 1 TicketNum
            FROM TicketsTable
            WHERE TicketNum LIKE :prefix
            ORDER BY TicketNum DESC
        """), {"prefix": f"{prefix}%"})

        row = result.fetchone()
        if not row:
            return f"{prefix}00001"

        last_ticket = row[0]
        match = re.search(r"(\d+)$", last_ticket)
        if match:
            next_num = int(match.group(1)) + 1
            return f"{prefix}{next_num:05d}"
        else:
            raise ValueError(f"Could not extract numeric part from TicketNum: {last_ticket}")

    def create_ticket_from_chat(self, session, session_id: str, prefix: str = "SFHD-"):
        from models.ticket import Ticket
        from models.user import User
        from datetime import datetime

        chat = session.query(ChatLog).filter(ChatLog.SessionID == session_id).first()
        if not chat:
            raise ValueError(f"Chat with ID {session_id} not found")

        user = session.query(User).filter(User.UserID == chat.UserID).first()
        ticket_num = self.generate_next_ticket_num(session, prefix)

        new_ticket = Ticket(
            TicketNum=ticket_num,
            UserID=chat.UserID or "0",
            UserName=user.Name if user else "0",
            TixSubject=f"Chat Escalation - Session {chat.SessionID}",
            TixDescription=f"User Message: {chat.UserMessage}\n\nBot Response: {chat.BotResponse}",
            Resolution_Doc=None,
            TixStatus="Open",
            Tech_Name=None,
            Ticket_Open=chat.Timestamp or datetime.utcnow(),
            Ticket_Close=None
        )
        session.add(new_ticket)
        return new_ticket
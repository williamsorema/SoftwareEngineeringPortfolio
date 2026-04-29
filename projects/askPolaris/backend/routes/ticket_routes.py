# backend/routes/prompt_escalate.py
# when API is called, save the chatID + relevant info to dbo.TicketsTable 
# to call /prompt_escalate/[chatID] jfhgbaskjdhfkjasdhfjk

# TODO: generate ticket description from chat log
# TODO: add description to ticket
# TODO: adjust Timestamp
# TODO: look into using dbo.ChatSessionTable instead of dbo.ChatLogTable
# TODO: fix and organize URL prefixes

from flask import Blueprint, request, jsonify
from datetime import datetime
from run import sql_service
from models.ticket import Ticket
from models.user import User
from models.chat_log import ChatLog
from services.ticket_service import TicketService
from sqlalchemy import text, desc
from sqlalchemy.exc import IntegrityError

ticket_escalate_bp = Blueprint("ticket_escalate_bp", __name__, url_prefix="/api/ticket_escalate")
ticket_svc = TicketService()

@ticket_escalate_bp.route("", methods=["POST"])
def escalate_ticket():
    """
    Escalates a chat to a ticket. Places the chat into the dbo.TicketsTable.
    """
    data = request.get_json()
    if "SessionID" not in data:
        return jsonify({"success": False, "message": "Missing required field: SessionID"}), 400

    session = sql_service.SessionLocal()
    try:
        new_ticket = ticket_svc.create_ticket_from_chat(session, session_id=data["SessionID"])
        session.commit()

        return jsonify({
            "success": True,
            "message": "Chat successfully escalated to ticket",
            "ticket": {
                "ticketNum": new_ticket.TicketNum,
                "userID": new_ticket.UserID,
                "userName": new_ticket.UserName,
                "subject": new_ticket.TixSubject,
                "status": new_ticket.TixStatus,
                "openTime": new_ticket.Ticket_Open.isoformat()
            }
        }), 201
    
    except IntegrityError as e:
        session.rollback()
        if hasattr(e.orig, "args") and "2627" in str(e.orig.args[0]):
            return jsonify({
                "message": "Error: A ticket with this sessionID already exists.",
                "success": False
            }), 400
        return jsonify({
            "success": False,
            "message": f"Database integrity error: {str(e)}"
        }), 500
    
    except ValueError as e:
        session.rollback()
        return jsonify({
            "success": False,
            "message": str(e)
        }), 404
    
    except Exception as e:
        session.rollback()
        return jsonify({
            "success": False,
            "message": f"Error creating ticket: {str(e)}"
        }), 500
    finally:
        session.close()

"""
Maybe do this?

@ticket_escalate_bp.route("/<session_id>/recent_messages", methods=["GET"])
def recent_user_messages(session_id):
    limit = int(request.args.get("limit", 5))

thus, 

GET /ticket_escalate/sess001/recent_messages?limit=3
"""
@ticket_escalate_bp.route("/recent_messages", methods=["GET"])
def recent_user_messages():
    """
    Returns the last N user messages for a given SessionID.
    example: /ticket_escalate/recent_messages?SessionID=sess002&limit=5
    """ 
    session_id = request.args.get("SessionID")
    if not session_id:
        return jsonify({"success": False, "message": "Missing SessionID"}), 400
    limit = int(request.args.get("limit", 5))
    session = sql_service.SessionLocal()
    try:
        messages = ticket_svc.get_last_user_messages(session, session_id, limit)
        return jsonify({"success": True, "messages": messages}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        session.close()
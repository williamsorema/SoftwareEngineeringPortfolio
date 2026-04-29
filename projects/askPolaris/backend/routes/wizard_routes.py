# routes/wizard_routes.py

from flask import Blueprint, request, jsonify
from services.wizard_service import WizardService
import logging

logger = logging.getLogger(__name__)

# Create wizard service instance
wizard_service = WizardService()

# Create blueprint
wizard_bp = Blueprint("wizard", __name__, url_prefix="/api/wizard")


@wizard_bp.route("/<session_id>/select", methods=["POST"])
def select_choice(session_id):
    """
    Record a wizard selection (intent, category, type, persona).
    
    Expected JSON body:
    {
        "userId": "user123",
        "key": "intent|category|type|persona",
        "value": "selected_value"
    }
    
    Returns:
    {
        "sessionId": "session_id",
        "nextKey": "next_key_to_collect|null"
    }
    """
    data = request.get_json()
    user_id = data.get("userId")
    key = data.get("key")
    value = data.get("value")

    if not user_id:
        return jsonify({"error": "Missing userId"}), 400
    if not key:
        return jsonify({"error": "Missing key"}), 400
    if not value:
        return jsonify({"error": "Missing value"}), 400

    try:
        result = wizard_service.select_choice(user_id, key, value, session_id)
        logger.info(f"Wizard selection recorded: user={user_id}, session={session_id}, {key}={value}")
        return jsonify(result), 200
    except ValueError as e:
        logger.warning(f"Wizard selection validation error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Wizard selection error: {e}")
        return jsonify({"error": str(e)}), 500


@wizard_bp.route("/<session_id>/selections", methods=["GET"])
def get_wizard_selections(session_id):
    """
    Get all wizard selections for a session.
    
    Returns:
    {
        "intent": "value",
        "category": "value", 
        "type": "value",
        "stage": "current_stage",
        ...
    }
    """
    try:
        selections = wizard_service.get_wizard_selections(session_id)
        logger.debug(f"Retrieved wizard selections for session {session_id}: {selections}")
        return jsonify(selections), 200
    except ValueError as e:
        logger.warning(f"Wizard selections retrieval error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Wizard selections error: {e}")
        return jsonify({"error": str(e)}), 500


@wizard_bp.route("/<session_id>/stage", methods=["GET"])
def get_wizard_stage(session_id):
    """
    Get the current wizard stage for a session.
    
    Returns:
    {
        "stage": "current_stage|null",
        "isComplete": true|false
    }
    """
    try:
        stage = wizard_service.get_wizard_stage(session_id)
        selections = wizard_service.get_wizard_selections(session_id)
        is_complete = wizard_service.is_wizard_complete(selections)
        
        result = {
            "stage": stage,
            "isComplete": is_complete
        }
        
        logger.debug(f"Wizard stage for session {session_id}: {result}")
        return jsonify(result), 200
    except ValueError as e:
        logger.warning(f"Wizard stage retrieval error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Wizard stage error: {e}")
        return jsonify({"error": str(e)}), 500


@wizard_bp.route("/<session_id>/reset", methods=["POST"])
def reset_wizard(session_id):
    """
    Reset wizard data for a session.
    
    Optional JSON body:
    {
        "confirm": true
    }
    
    Returns:
    {
        "success": true|false,
        "message": "status_message"
    }
    """
    data = request.get_json() if request.get_json() else {}
    confirm = data.get("confirm", False)
    
    if not confirm:
        return jsonify({
            "error": "Reset requires confirmation",
            "message": "Include 'confirm': true in request body"
        }), 400

    try:
        success = wizard_service.reset_wizard(session_id)
        
        if success:
            logger.info(f"Wizard reset successful for session {session_id}")
            return jsonify({
                "success": True,
                "message": "Wizard data reset successfully"
            }), 200
        else:
            logger.warning(f"No wizard data found to reset for session {session_id}")
            return jsonify({
                "success": False,
                "message": "No wizard data found for this session"
            }), 200
            
    except ValueError as e:
        logger.warning(f"Wizard reset error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Wizard reset error: {e}")
        return jsonify({"error": str(e)}), 500


@wizard_bp.route("/select", methods=["POST"])
def select_choice_without_session():
    """
    Record a wizard selection without specifying session ID.
    This will find or create an appropriate session.
    
    Expected JSON body:
    {
        "userId": "user123",
        "key": "intent|category|type|persona",
        "value": "selected_value"
    }
    
    Returns:
    {
        "sessionId": "session_id",
        "nextKey": "next_key_to_collect|null"
    }
    """
    data = request.get_json()
    user_id = data.get("userId")
    key = data.get("key")
    value = data.get("value")

    if not user_id:
        return jsonify({"error": "Missing userId"}), 400
    if not key:
        return jsonify({"error": "Missing key"}), 400
    if not value:
        return jsonify({"error": "Missing value"}), 400

    try:
        result = wizard_service.select_choice(user_id, key, value, session_id=None)
        logger.info(f"Wizard selection recorded (new session): user={user_id}, {key}={value}")
        return jsonify(result), 200
    except ValueError as e:
        logger.warning(f"Wizard selection validation error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Wizard selection error: {e}")
        return jsonify({"error": str(e)}), 500
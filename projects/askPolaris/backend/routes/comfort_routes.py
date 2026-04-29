from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from config import engine
from services.comfort_service import ComfortService

comfort_bp = Blueprint("comfort_bp", __name__, url_prefix="/api")
comfort_service = ComfortService()  # Create a single instance to be used across routes

@comfort_bp.route("/comfort/submit", methods=["POST"])
def submit_comfort_level():
    data = request.json

    try:
        with Session(engine) as session:
            comfort_service.db_session = session  # Set the session for this request
            comfort_service.save_comfort_assessment(data)
            return jsonify({"message": "Comfort level assessment submitted successfully"}), 201
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@comfort_bp.route("/comfort/assessment", methods=["GET"])
def get_comfort_assessment():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id parameter is required"}), 400

    try:
        with Session(engine) as session:
            comfort_service.db_session = session
            assessment = comfort_service.get_comfort_assessment(user_id)
            if assessment:
                return jsonify(assessment.to_dict()), 200
            else:
                return jsonify({"message": "No assessment found for this user"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

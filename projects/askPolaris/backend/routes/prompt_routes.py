from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from models.prompt import PromptCategory, PromptSubcategory
from config import engine
from services.prompt_service import PromptService

prompt_bp = Blueprint("prompt_bp", __name__, url_prefix="/api")
prompt_service = PromptService()  # Create a single instance to be used across routes

@prompt_bp.route("/prompts/intents", methods=["GET"])
def get_intents():
    # Return the three top‐level wizard intents
    return jsonify(prompt_service.fetch_intents()), 200

@prompt_bp.route("/prompts/types", methods=["GET"])
def get_types():
    """
    Query params:
      - category (str): the chosen category
      - user_id  (str): the current user
    """
    category = request.args.get("category")
    user_id  = request.args.get("user_id")

    with Session(engine) as session:
        prompt_service.db_session = session  # Set the session for this request
        
        # Hardware and Accessories come from the user's Inventory
        if category == "Hardware":
            payload, status = prompt_service.handle_hardware_prompt(user_id)
            return jsonify(payload), status

        if category == "Accessories":
            payload, status = prompt_service.handle_accessory_prompt(user_id)
            return jsonify(payload), status

        # All other categories use the static map
        return jsonify(prompt_service.fetch_types(category)), 200
    
@prompt_bp.route("/categories", methods=["GET"])
def get_all_prompt_categories():
    """Fetch all prompt categories from the database."""
    with Session(engine) as session:
        categories = session.query(PromptCategory).order_by(PromptCategory.DisplayOrder).all()
        return jsonify([
            {
                "CategoryID": cat.CategoryID,
                "Name": cat.Name,
                "DisplayOrder": cat.DisplayOrder
            } for cat in categories
        ]), 200


@prompt_bp.route("/subcategories/<int:category_id>", methods=["GET"])
def get_subcategories_by_category(category_id):
    """Fetch subcategories that match a specific category ID."""
    with Session(engine) as session:
        subcategories = session.query(PromptSubcategory)\
                               .filter_by(CategoryID=category_id)\
                               .order_by(PromptSubcategory.DisplayOrder)\
                               .all()
        return jsonify([
            {
                "SubcategoryID": sub.SubcategoryID,
                "CategoryID": sub.CategoryID,
                "Name": sub.Name,
                "DisplayOrder": sub.DisplayOrder
            } for sub in subcategories
        ]), 200


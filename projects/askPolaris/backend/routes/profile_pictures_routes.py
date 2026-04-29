from flask import send_file, Blueprint, request, jsonify
#from services.profile_pictures_service import upload_profile_picture, get_profile_picture
from services.profile_pictures_service import (
    upload_profile_picture,
    get_profile_picture_stream,
    get_picture_sas_url,
    get_cache_stats,
    clear_user_cache
)

from run import sql_service
from models import User

bp = Blueprint("profile_pictures", __name__, url_prefix="/api/profile-picture")

@bp.route("/upload", methods=["POST"])
def upload_picture():
    
    user_id = request.form.get("user_id")
    image_file = request.files.get("image")

    # Check for missing fields
    if not user_id:
        return jsonify({"error": "Missing user_id"}), 400
    if not image_file:
        return jsonify({"error": "Missing image file"}), 400

    # Validate user ID against the database
    session = sql_service.SessionLocal()
    try:
        user = session.query(User).filter_by(UserID=user_id).first()
        if not user:
            return jsonify({"error": f"User with ID '{user_id}' not found"}), 404
    except Exception as e:
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    finally:
        session.close()    # Try uploading the image to blob storage
    try:
        result = upload_profile_picture(user_id, image_file)
        
        # Update the user's profile picture URL in the database
        session = sql_service.SessionLocal()
        try:
            user = session.query(User).filter_by(UserID=user_id).first()
            if user:
                user.Profile_Picture_URL = result["blob_name"]  # Only store 'SF001.png'
                session.commit()
                
                # Generate fresh SAS URL for immediate frontend use
                sas_url = get_picture_sas_url(user_id)
                
                return jsonify({
                    "success": True,
                    "blob_name": result["blob_name"],
                    "profile_picture_url": sas_url  # Return SAS URL for frontend
                }), 200
        except Exception as e:
            session.rollback()
            return jsonify({"error": f"Failed to update profile URL in database: {str(e)}"}), 500
        finally:
            session.close()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@bp.route("/get-picture-url", methods=["GET"])
def get_picture_url():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "Missing user_id"}), 400

    try:
        sas_url = get_picture_sas_url(user_id)
        if sas_url:
            return jsonify({"url": sas_url}), 200
        else:
            return jsonify({"error": "Profile picture not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/get-picture", methods=["GET"])
def get_picture():
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "Missing user_id"}), 400

    try:
        image_stream, content_type = get_profile_picture_stream(user_id)
        if image_stream and content_type:
            return send_file(
                image_stream,
                mimetype=content_type,
                as_attachment=False,
                download_name=f"{user_id}{'.png' if content_type == 'image/png' else '.jpeg'}"
            )
        return jsonify({"error": "Profile picture not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@bp.route("/cache-stats", methods=["GET"])
def get_cache_statistics():
    """Get SAS URL cache statistics for monitoring"""
    try:
        stats = get_cache_stats()
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@bp.route("/clear-cache/<user_id>", methods=["DELETE"])
def clear_user_cache_endpoint(user_id):
    """Clear cached SAS URLs for a specific user"""
    try:
        clear_user_cache(user_id)
        return jsonify({"message": f"Cache cleared for user {user_id}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

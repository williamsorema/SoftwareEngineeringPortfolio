from flask import Blueprint, request, jsonify
# service inported from run.py which connects at run
from run import sql_service
from models import User
from services import UserService

login_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
user_service = UserService()  # Create a single instance to be used across routes


@login_bp.route("/register-basic", methods=["POST"])
def register_basic():
    data = request.get_json()

    name = data.get("Name")
    email = data.get("Email")

    if not name or not email:
        return jsonify({"error": "Name and Email are required"}), 400

    session = sql_service.SessionLocal()

    try:
        user_service.db_session = session
        user_id = user_service.generate_next_user_id()

        # Check for existing user
        existing = session.query(User).filter_by(Email=email).first()
        if existing:
            return jsonify({"error": "User already exists"}), 409

        # Create user with only name and email
        new_user = User(
            UserID=user_id,
            Name=name,
            Email=email,
            Personnel_Type="",  # fill later via update route
            Rank_Grade="",
            Job_Title="",
            Organization="",
            Duty_Location="",
            Profile_Picture_URL=""  
        )

        session.add(new_user)
        session.commit()

        return jsonify({
            "success": True,
            "message": "User created successfully with basic info",
            "UserID": user_id,
            "Name": name,
            "Email": email
        }), 201

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        session.close()


@login_bp.route("/register-expanded", methods=["PUT"])
def register_expanded():
    data = request.get_json()
    user_id = data.get("UserID")

    if not user_id:
        return jsonify({"error": "UserID is required in the request body"}), 400

    session = sql_service.SessionLocal()

    try:
        user = session.query(User).filter_by(UserID=user_id).first()
        if not user:
            return jsonify({"error": "User not found"}), 404

        # Required fields to complete registration
        required_fields = [
            "Personnel_Type", "Rank_Grade", "Job_Title",
            "Organization", "Duty_Location", "Profile_Picture_URL"
        ]

        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({"error": f"Missing required field: {field}"}), 400

        # Update required fields
        user.Personnel_Type = data["Personnel_Type"]
        user.Rank_Grade = data["Rank_Grade"]
        user.Job_Title = data["Job_Title"]
        user.Organization = data["Organization"]
        user.Duty_Location = data["Duty_Location"]
        user.Profile_Picture_URL = data["Profile_Picture_URL"]

        # ✅ Allow updating email if provided
        if "Email" in data and data["Email"]:
            existing = session.query(User).filter(User.Email == data["Email"], User.UserID != user_id).first()
            if existing:
                return jsonify({"error": "Email already in use by another user."}), 409
            user.Email = data["Email"]

        # Optional fields
        optional_fields = [
            "Professional_Summary", "Job_Experience", "Education",
            "Licenses_Certifications", "Skills", "Awards_Recognition",
            "User_Interest"
        ]

        for field in optional_fields:
            if field in data:
                setattr(user, field, data[field])

        session.commit()
        return jsonify({"message": "User profile updated successfully"}), 200

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        session.close()


# @login_bp.route("/register", methods=["POST"])
# def create_user():
#     data = request.get_json()
#     email = data.get("Email")
#     name = data.get("Name")
#     job_title = data.get("Job_Title")
#     organization = data.get("Organization")
#     personnel_type = data.get("Personnel_Type")
#     rank_grade = data.get("Rank_Grade")
#     duty_location = data.get("Duty_Location")
#     professional_summary = data.get("Professional_Summary")
#     job_experience = data.get("Job_Experience")
#     education = data.get("Education")
#     licenses_certifications = data.get("Licenses_Certifications")
#     skills = data.get("Skills")
#     awards_recognition = data.get("Awards_Recognition")
#     user_interest = data.get("User_Interest")
#     profile_picture_url = data.get("Profile_Picture_URL")

#     if not email or not name or not personnel_type or not rank_grade or not job_title or not organization or not duty_location:
#         return jsonify({"error": "Missing required fields"}), 400

#     session = sql_service.SessionLocal()

#     try:
#         # generate a new user ID using the service
#         user_service.db_session = session  # <-- FIX
#         user_id = user_service.generate_next_user_id()


#         # check if user already exists
#         existing = session.query(User).filter_by(Email=email).first()
#         if existing:
#             return jsonify({"error": "User already exists"}), 409

#         new_user = User(
#             UserID=user_id,
#             Personnel_Type=personnel_type,
#             Rank_Grade=rank_grade,
#             Email=email,
#             Name=name,
#             Job_Title=job_title,
#             Organization=organization,
#             Duty_Location=duty_location,
#             Professional_Summary=professional_summary,
#             Job_Experience=job_experience,
#             Education=education,
#             Licenses_Certifications=licenses_certifications,
#             Skills=skills,
#             Awards_Recognition=awards_recognition,
#             User_Interest=user_interest
#             Profile_Picture_URL=profile_picture_url
#         )

#         session.add(new_user)
#         session.commit()
#         return jsonify({
#             "success": True,
#             "message": "User created successfully",
#             "UserID": user_id,
#             "Personnel_Type": personnel_type,
#             "Rank_Grade": rank_grade,
#         }), 201

#     except Exception as e:
#         session.rollback()
#         return jsonify({"error": str(e)}), 500

#     finally:
#         session.close()



@login_bp.route("/<user_id>", methods=["GET"])
def get_user_profile(user_id):
    session = sql_service.SessionLocal()
    user_service.db_session = session

    try:
        # query specific user by ID using the service
        user = user_service.get_user_by_id(user_id)
        
        if not user:
            return jsonify({
                "success": False,
                "message": f"User with ID {user_id} not found"
            }), 404

        # return user profile with all fields
        return jsonify({
            "success": True,
            "user": {
                "UserID": user.UserID,
                "Email": user.Email,
                "Name": user.Name,
                "Job_Title": user.Job_Title,
                "Organization": user.Organization,
                "Duty_Location": user.Duty_Location,
                "Professional_Summary": user.Professional_Summary,
                "Job_Experience": user.Job_Experience,
                "Education": user.Education,
                "Licenses_Certifications": user.Licenses_Certifications,
                "Skills": user.Skills,
                "Awards_Recognition": user.Awards_Recognition,
                "User_Interest": user.User_Interest,
                "Personnel_Type": user.Personnel_Type,
                "Rank_Grade": user.Rank_Grade,
                "Profile_Picture_URL": user.Profile_Picture_URL
            }
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

    finally:
        session.close()

# login blueprint
@login_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("Email")
    name = data.get("Name")

    if not email or not name:
        return jsonify({"success": False, "message": "Missing Email or Name"}), 400

    session = sql_service.SessionLocal()
    user_service.db_session = session

    try:
        user = session.query(User).filter_by(Email=email, Name=name).first()

        if user:
            return jsonify({
                "success": True,
                "message": "Login successful",
                "user": {
                    "UserID": user.UserID,
                    "Name": user.Name,
                    "Email": user.Email,
                    "Personnel_Type": user.Personnel_Type,
                    "Rank_Grade": user.Rank_Grade,
                    "Job_Title": user.Job_Title,
                    "Organization": user.Organization,
                    "Duty_Location": user.Duty_Location,
                    "Profile_Picture_URL": user.Profile_Picture_URL
                }
            }), 200
        else:
            return jsonify({"success": False, "message": "Invalid Email or Name"}), 401

    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500

    finally:
        session.close()
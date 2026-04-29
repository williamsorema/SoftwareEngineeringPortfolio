from flask import Blueprint, jsonify
from sqlalchemy.orm import Session
from config import engine
from models.software import Software
from services.software_service import SoftwareService

software_bp = Blueprint("software", __name__, url_prefix="/api/software")
software_service = SoftwareService()

@software_bp.route("/", methods=["GET"])
def get_all_software_options():
    """Fetch all software options from the database."""
    try:
        with Session(engine) as session:
            software_options = session.query(Software).order_by(Software.DisplayOrder).all()  # <-- changed here
            return jsonify([
                {
                    "SoftwareID": s.SoftwareID,
                    "Name": s.Name,
                    "VersionLabel": s.VersionLabel,
                    "Vendor": s.Vendor,
                    "DisplayOrder": s.DisplayOrder,
                    "IsActive": s.IsActive,
                    "CreatedAt": s.CreatedAt.isoformat() if s.CreatedAt else None
                } for s in software_options
            ]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

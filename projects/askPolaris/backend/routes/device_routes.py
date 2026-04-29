# Device options routes
from flask import Blueprint, jsonify, request
from services import DeviceService
from sqlalchemy.orm import Session
from config import engine

device_bp = Blueprint("device_bp", __name__, url_prefix="/api")
device_service = DeviceService()


@device_bp.route("/device-options", methods=["GET"])
def get_device_options():
    """
    Returns all active device options, ordered by category and DisplayOrder.
    Response: [
        {
            "deviceId": 1,
            "category": "Laptop",
            "displayName": "HP ELITEBOOK X360 830 G6"
        },
        ...
    ]
    """
    devices = device_service.get_all_active_devices()
    return jsonify(devices)


@device_bp.route("/device-options/<string:category>", methods=["GET"])
def get_devices_by_category(category):
    """
    Returns active devices for a given category (e.g., Laptop, Mobile, Printer)
    URL: /api/device-options/Laptop
    """
    devices = device_service.get_active_devices_by_category(category)
    return jsonify(devices)

# get devices by userID
@device_bp.route("/device-options/user/<string:user_id>", methods=["GET"])
def get_user_devices(user_id):
    """
    Retrieves all devices currently held by a user.
    Example: GET /api/device-options/user/SF001
    
    Response format:
    {
        "UserID": "SF001",
        "devices": [
            {
                "userInventoryId": 1,
                "deviceId": 5,
                "category": "Laptop",
                "displayName": "HP ELITEBOOK X360 830 G6",
                "serialNumber": "ABC123",
                "assignedDate": "2024-01-15T10:30:00",
                "notes": "Primary work laptop"
            }
        ],
        "accessories": [...]
    }
    """
    try:
        with Session(engine) as session:
            data = device_service.get_user_devices(session, user_id)
            return jsonify({
                "UserID": user_id,
                "devices": data["devices"],
                "accessories": data["accessories"]
            }), 200
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# update devices for userID
@device_bp.route("/device-options/update/<string:user_id>", methods=["PUT"])
def update_user_device(user_id):
    """
    Updates existing device assignments for a user.
    
    Expected request body:
    {
        "updated_devices": [
            {
                "userInventoryId": 1,
                "serialNumber": "NEW123",
                "notes": "Updated notes",
                "isActive": true
            }
        ]
    }
    """
    data = request.get_json()
    updated_devices = data.get("updated_devices")

    if not updated_devices:
        return jsonify({"error": "updated_devices is required"}), 400

    try:
        result = device_service.update_user_devices(user_id, updated_devices)
        return jsonify({"message": "Device inventory updated", "result": result}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@device_bp.route("/device-options/assign", methods=["POST"])
def assign_user_device():
    """
    Assigns devices to a user. This replaces all current active devices.
    
    Expected request body:
    {
        "UserID": "SF001", 
        "devices": [
            {
                "deviceId": 1,
                "serialNumber": "ABC123",
                "notes": "Primary laptop"
            },
            {
                "deviceId": 5,
                "serialNumber": "XYZ789", 
                "notes": "Work phone"
            }
        ]
    }
    """
    data = request.get_json()
    user_id = data.get("UserID")
    devices = data.get("devices", [])
    
    if not user_id or not devices:
        return jsonify({"error": "UserID and devices are required"}), 400
    try:
        result = device_service.assign_device_to_user(user_id, devices)
        return jsonify({"message": "Devices assigned successfully", "result": result}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# New endpoint: Add a single device to user
@device_bp.route("/device-options/add", methods=["POST"])
def add_single_device():
    """
    Adds a single device to a user's inventory without affecting existing devices.
    
    Expected request body:
    {
        "UserID": "SF001",
        "deviceId": 1,
        "serialNumber": "ABC123",
        "notes": "Additional device"
    }
    """
    data = request.get_json()
    user_id = data.get("UserID")
    device_id = data.get("deviceId")
    serial_number = data.get("serialNumber")
    notes = data.get("notes")
    
    if not user_id or not device_id:
        return jsonify({"error": "UserID and deviceId are required"}), 400
        
    try:
        result = device_service.add_device_to_user(user_id, device_id, serial_number, notes)
        return jsonify({"message": "Device added successfully", "result": result}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# New endpoint: Remove a device from user
@device_bp.route("/device-options/remove", methods=["DELETE"])
def remove_device():
    """
    Removes (deactivates) a specific device from a user's inventory.
    
    Expected request body:
    {
        "UserID": "SF001",
        "userInventoryId": 1
    }
    """
    data = request.get_json()
    user_id = data.get("UserID")
    user_inventory_id = data.get("userInventoryId")
    
    if not user_id or not user_inventory_id:
        return jsonify({"error": "UserID and userInventoryId are required"}), 400
        
    try:
        result = device_service.remove_device_from_user(user_id, user_inventory_id)
        return jsonify({"message": "Device removed successfully", "result": result}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

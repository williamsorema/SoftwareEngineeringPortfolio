import os
from io import BytesIO
from datetime import datetime, timedelta
from functools import lru_cache
import config
from clients.azure_blob import AzureBlobClient

# Load from environment
connection_str = config.AZURE_STORAGE_CONNECTION_STRING
container_name = config.AZURE_BLOB_CONTAINER_PROFILE_PICTURES

if not connection_str:
    raise ValueError("AZURE_STORAGE_CONNECTION_STRING is not set in environment variables.")

if not container_name:
    raise ValueError("AZURE_BLOB_CONTAINER_PROFILE_PICTURES is not set in environment variables.")

# Initialize AzureBlobClient
azure_blob_client = AzureBlobClient(
    connection_string=config.AZURE_STORAGE_CONNECTION_STRING,
    container_name=config.AZURE_BLOB_CONTAINER_PROFILE_PICTURES
)

# Simple in-memory cache for SAS URLs
_sas_url_cache = {}

def _generate_cache_key(user_id: str, expiry_minutes: int) -> str:
    """Generate cache key for SAS URLs"""
    return f"{user_id}:{expiry_minutes}"

def _is_cache_valid(cache_entry: dict, buffer_minutes: int = 60) -> bool:
    """Check if cached SAS URL is still valid with buffer time"""
    if not cache_entry:
        return False
    
    cached_time = cache_entry.get('cached_at')
    expiry_minutes = cache_entry.get('expiry_minutes', 1440)
    
    if not cached_time:
        return False
    
    # Check if URL expires within buffer_minutes
    expires_at = cached_time + timedelta(minutes=expiry_minutes - buffer_minutes)
    return datetime.utcnow() < expires_at

def get_picture_sas_url(user_id, expiry_minutes=1440):
    """Get SAS URL with intelligent caching to reduce Azure Storage API calls"""
    
    cache_key = _generate_cache_key(user_id, expiry_minutes)
    
    # Check cache first (with 1-hour buffer before expiry)
    if cache_key in _sas_url_cache:
        cache_entry = _sas_url_cache[cache_key]
        if _is_cache_valid(cache_entry, buffer_minutes=60):
            print(f"[CACHE HIT] Returning cached SAS URL for user {user_id}")
            return cache_entry['url']
        else:
            print(f"[CACHE EXPIRED] Refreshing SAS URL for user {user_id}")
    
    # Generate new SAS URL
    for ext in [".png", ".jpeg", ".jpg"]:
        blob_name = f"{user_id}{ext}"
        if azure_blob_client.blob_exists(blob_name):
            new_url = azure_blob_client.generate_sas_url(blob_name, expiry_minutes=expiry_minutes, read=True)
            
            # Cache the new URL
            _sas_url_cache[cache_key] = {
                'url': new_url,
                'cached_at': datetime.utcnow(),
                'expiry_minutes': expiry_minutes,
                'user_id': user_id
            }
            
            print(f"[CACHE MISS] Generated and cached new SAS URL for user {user_id}")
            return new_url
    
    return None

def clear_user_cache(user_id: str):
    """Clear cached SAS URLs for a specific user (useful after profile picture updates)"""
    keys_to_remove = [key for key in _sas_url_cache.keys() if key.startswith(f"{user_id}:")]
    for key in keys_to_remove:
        del _sas_url_cache[key]
    print(f"[CACHE CLEAR] Cleared cached SAS URLs for user {user_id}")

def get_cache_stats():
    """Get cache statistics for monitoring"""
    total_entries = len(_sas_url_cache)
    valid_entries = sum(1 for entry in _sas_url_cache.values() if _is_cache_valid(entry))
    expired_entries = total_entries - valid_entries
    
    return {
        'total_entries': total_entries,
        'valid_entries': valid_entries,
        'expired_entries': expired_entries,
        'cache_hit_ratio': 'N/A'  # Would need request counting for this
    }


def upload_profile_picture(user_id, image_file):
    ext = os.path.splitext(image_file.filename)[1].lower()
    if ext not in [".png", ".jpeg", ".jpg"]:
        raise ValueError("Only .png, .jpeg, or .jpg files are allowed.")

    blob_name = f"{user_id}{ext}"

    # Delete any other existing profile pictures for the same user with different extensions
    for other_ext_check in [".png", ".jpeg", ".jpg"]:
        other_blob_name_check = f"{user_id}{other_ext_check}"
        if other_blob_name_check != blob_name:
            if azure_blob_client.blob_exists(other_blob_name_check):
                azure_blob_client.delete_blob(other_blob_name_check)

    # Upload new picture using the client
    azure_blob_client.upload_blob(blob_name, image_file.read(), overwrite=True)
    
    # Clear cached SAS URLs for this user since they uploaded a new picture
    clear_user_cache(user_id)
    
    return {
    "user_id": user_id,
    "blob_name": blob_name
    }

# New name, more descriptive for streaming use
def get_profile_picture_stream(user_id):    
    # Try all relevant extensions
    for ext in [".png", ".jpeg", ".jpg"]:
        blob_name = f"{user_id}{ext}"
        if azure_blob_client.blob_exists(blob_name):
            stream = azure_blob_client.download_blob_stream(blob_name)
            if stream:
                content_type = "image/png" if ext == ".png" else "image/jpeg"
                return stream, content_type

    return None, None
import time
import os
from werkzeug.utils import secure_filename
from azure.storage.blob import ContentSettings
from clients.azure_blob import AzureBlobClient
from services.queue_service import queue_service
import config
import uuid

class UploadService:
    def __init__(self):
        # Use the chat media container specifically
        self.blob_client = AzureBlobClient(
            connection_string=config.AZURE_STORAGE_CONNECTION_STRING,
            container_name=config.AZURE_BLOB_CONTAINER_CHAT_MEDIA
        )
    
    def upload_file_and_enqueue(self, file, sessionId, question):
        """
        Uploads a file to Azure Blob Storage and enqueues a message for processing.
        Returns the blob URL, original filename, and blob name.
        
        Args:
            file: The file to upload.
            sessionId: The session ID.
            question: The user's question about the file.
        """
        if not file or not file.filename:
            raise ValueError("No file provided or file has no name")
        
        # Extract filename from file object
        filename = secure_filename(file.filename)
        
        # Generate a unique blob name
        media_id = str(uuid.uuid4())
        ext = filename.split('.')[-1] if '.' in filename else 'bin'
        blob_name = f"{sessionId}/raw_{media_id}.{ext}"

        # Determine content type from file
        content_type = file.mimetype or 'application/octet-stream'
        content_settings = ContentSettings(content_type=content_type)
        
        # Reset file pointer to beginning
        file.seek(0)
        
        # Upload to blob storage
        self.blob_client.upload_blob(
            blob_name=blob_name,
            data=file,
            overwrite=True,
            content_settings=content_settings
        )
        
        # Enqueue for background processing, sending the UUID as the mediaId
        queue_service.enqueue_chat_message(session_id=sessionId, media_id=media_id, file_name=filename, question=question)

        # Construct the blob URL
        blob_url = f"https://{self.blob_client.blob_service_client.account_name}.blob.core.windows.net/{self.blob_client.container_name}/{blob_name}"
        
        return blob_url, filename, blob_name, media_id

# Create a singleton instance
upload_service = UploadService()
"""
Module for Azure Blob Storage integration.
Handles operations for various blob storage interactions.
"""
from datetime import datetime, timedelta
from azure.storage.blob import (
    BlobServiceClient,
    BlobSasPermissions,
    generate_blob_sas
)
from io import BytesIO
import config

class AzureBlobClient:
    def __init__(self, connection_string, container_name):
        if not connection_string:
            raise ValueError("Azure Blob Storage connection string is required.")
        if not container_name:
            raise ValueError("Azure Blob Storage container name is required.")

        self.connection_string = connection_string
        self.container_name = container_name
        self.blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
        self.container_client = self.blob_service_client.get_container_client(self.container_name)

    def generate_sas_url(self, blob_name, expiry_minutes=60, read=True, write=False, delete=False, create=False):
        """Generates a SAS URL for a blob."""
        permissions = BlobSasPermissions(
            read=read,
            write=write,
            delete=delete,
            create=create
            # Add other permissions as needed (e.g., add=True, list=True)
        )
        sas_token = generate_blob_sas(
            account_name=self.blob_service_client.account_name,
            container_name=self.container_name,
            blob_name=blob_name,
            account_key=self.blob_service_client.credential.account_key,
            permission=permissions,
            expiry=datetime.utcnow() + timedelta(minutes=expiry_minutes)
        )
        # Use the blob service client's URL to get the correct endpoint suffix
        base_url = self.blob_service_client.url.rstrip('/')
        return f"{base_url}/{self.container_name}/{blob_name}?{sas_token}"

    def upload_blob(self, blob_name, data, overwrite=True, content_settings=None):
        """Uploads data to a blob."""
        blob_client = self.container_client.get_blob_client(blob_name)
        blob_client.upload_blob(data, overwrite=overwrite, content_settings=content_settings)
        return blob_name

    def download_blob_stream(self, blob_name):
        """Downloads a blob's content into a BytesIO stream."""
        blob_client = self.container_client.get_blob_client(blob_name)
        if not blob_client.exists():
            return None
        
        stream = BytesIO()
        downloader = blob_client.download_blob()
        downloader.readinto(stream)
        stream.seek(0)
        return stream

    def delete_blob(self, blob_name):
        """Deletes a blob if it exists."""
        blob_client = self.container_client.get_blob_client(blob_name)
        if blob_client.exists():
            blob_client.delete_blob()
            return True
        return False

    def blob_exists(self, blob_name):
        """Checks if a blob exists."""
        blob_client = self.container_client.get_blob_client(blob_name)
        return blob_client.exists()

    def list_blobs(self, name_starts_with=None):
        """Lists blobs in the container, optionally filtered by a prefix."""
        return self.container_client.list_blobs(name_starts_with=name_starts_with)

    # Example of how get_document could be implemented if it's for text
    def get_document_text(self, blob_name):
        """Retrieves a text document from the blob storage."""
        stream = self.download_blob_stream(blob_name)
        if stream:
            return stream.read().decode('utf-8')
        return None
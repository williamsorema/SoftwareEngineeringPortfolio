"""
DEPRECATED: This worker is no longer used.
It was used to process media files and index them into Azure Search.
It is replaced by the new media processing service.
"""


import os
import json
import io
import logging
import sys
import numpy as np
import base64
from azure.storage.queue import QueueClient

# Add parent directory to path to allow sibling imports (config, clients)
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from clients.azure_blob import AzureBlobClient
from clients.azure_search import AzureSearchClient
from clients.azure_openai import AzureOpenAIClient
from clients.azure_queue import AzureQueueClient
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ChatMediaWorker:
    def __init__(self):
        self.blob_client = AzureBlobClient(
            connection_string=config.AZURE_STORAGE_CONNECTION_STRING,
            container_name=config.AZURE_BLOB_CONTAINER_CHAT_MEDIA
        )
        self.search_client = AzureSearchClient()
        self.openai_client = AzureOpenAIClient()
        self.queue_client = AzureQueueClient(
            connection_string=config.AZURE_STORAGE_CONNECTION_STRING,
            queue_name=config.PROCESS_QUEUE_NAME
        )

    def process_message(self, msg):
        try:
            logging.info(f"Raw message content: '{msg.content}'")
            logging.info(f"Message content type: {type(msg.content)}")
            
            # Decode Base64 message content
            try:
                decoded_content = base64.b64decode(msg.content).decode('utf-8')
                logging.info(f"Decoded message content: '{decoded_content}'")
            except Exception as decode_error:
                logging.error(f"Failed to decode Base64 message: {decode_error}")
                return
                
            msg_content = json.loads(decoded_content)
            sid = msg_content["sid"]
            media_id = msg_content["mediaId"] # This is the UUID
            file_name = msg_content.get("fileName", "")

            # Reconstruct the blob name using the same logic as the upload service
            ext = file_name.split('.')[-1] if '.' in file_name and file_name.split('.')[-1] else 'bin'
            blob_name = f"{sid}/raw_{media_id}.{ext}"

            logging.info(f"Processing message for session {sid}, reconstructed blob_name: {blob_name}")

            # 1. Download blob
            stream = self.blob_client.download_blob_stream(blob_name)
            if not stream:
                logging.error(f"Blob {blob_name} not found.")
                return

            # For now, assuming it's a text file.
            # More sophisticated text extraction can be added here (e.g. for PDF, DOCX)
            text = stream.getvalue().decode("utf-8", errors="ignore")

            # 2. Get embedding
            vector = self.openai_client.get_embeddings(text)

            # 3. Upsert to search index
            doc = {
                "MediaID": blob_name,
                "SessionID": sid,
                "FileName": file_name,
                "Content": text,
                "ContentVector": vector,
            }
            
            # Azure Search SDK expects a list of documents
            result = self.search_client.upload_documents(documents=[doc])
            
            if result[0].succeeded:
                logging.info(f"Successfully indexed {blob_name}")
                self.queue_client.delete_message(msg)
            else:
                logging.error(f"Failed to index {blob_name}: {result[0].error_message}")

        except Exception as e:
            logging.error(f"Error processing message: {e}")
            # Do not delete the message, it will be reprocessed after visibility timeout

    def run(self):
        logging.info("Worker started, listening for queue messages...")
        while True:
            messages = self.queue_client.receive_messages(max_messages=5)
            if messages:
                for msg in messages:
                    self.process_message(msg)
            else:
                # If no messages, wait a bit before polling again
                time.sleep(10)

if __name__ == "__main__":
    worker = ChatMediaWorker()
    worker.run() 
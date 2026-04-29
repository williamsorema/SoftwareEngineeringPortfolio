import json
from clients.azure_queue import AzureQueueClient
import config

class QueueService:
    def __init__(self):
        self.queue_client = AzureQueueClient(
            connection_string=config.AZURE_STORAGE_CONNECTION_STRING,
            queue_name=config.PROCESS_QUEUE_NAME
        )

    def enqueue_chat_message(self, session_id: str, media_id: str, file_name: str, question: str):
        """
        Enqueues a message for chat processing.
        
        Args:
            session_id (str): The session ID.
            media_id (str): The ID of the media to be processed (blob name).
            file_name (str): The original name of the file.
            question (str): The user's question about the file.
        """
        message = {
            'sid': session_id,
            'mediaId': media_id,
            'fileName': file_name,
            'question': question
        }
        self.queue_client.send_message(json.dumps(message))

# Create a singleton instance
queue_service = QueueService()
from azure.storage.queue import QueueServiceClient, QueueClient, TextBase64EncodePolicy
import config

class AzureQueueClient:
    def __init__(self, connection_string: str, queue_name: str):
        if not connection_string:
            raise ValueError("Azure Storage connection string is required.")
        if not queue_name:
            raise ValueError("Azure Storage queue name is required.")
        
        self.connection_string = connection_string
        self.queue_name = queue_name
        self.queue_service_client = QueueServiceClient.from_connection_string(self.connection_string)
        self.queue_client = self.queue_service_client.get_queue_client(self.queue_name, message_encode_policy=TextBase64EncodePolicy())

    def send_message(self, message_content: str):
        """Sends a message to the queue."""
        self.queue_client.send_message(message_content)

    def receive_messages(self, max_messages: int = 1):
        """Receives messages from the queue."""
        messages = self.queue_client.receive_messages(messages_per_page=max_messages)
        return list(messages)

    def delete_message(self, message):
        """Deletes a message from the queue."""
        self.queue_client.delete_message(message.id, message.pop_receipt)

    def peek_messages(self, max_messages: int = 1):
        """Peeks at messages in the queue without changing their visibility."""
        messages = self.queue_client.peek_messages(max_messages=max_messages)
        return list(messages)

    def get_queue_properties(self):
        """Gets queue properties, like approximate message count."""
        return self.queue_client.get_queue_properties() 
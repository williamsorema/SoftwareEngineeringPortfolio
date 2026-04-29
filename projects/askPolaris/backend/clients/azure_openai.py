import openai
import tiktoken
import logging
import numpy as np
from openai import AzureOpenAI

from config import (
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_DEPLOYMENT_NAME,
    AZURE_OPENAI_API_VERSION,
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME
)

class AzureOpenAIClient:
    def __init__(self):
        self.client = AzureOpenAI(
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_API_KEY,
            api_version=AZURE_OPENAI_API_VERSION
        )
        self.deployment_name = AZURE_OPENAI_DEPLOYMENT_NAME
        self.embedding_deployment_name = AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME
        self.tokenizer = tiktoken.encoding_for_model("gpt-4")
    
    def get_embeddings(self, text: str) -> list[np.float32]:
        """
        Generates embeddings for the given text and returns them as a list of single-precision floats.
        """
        response = self.client.embeddings.create(
            input=text,
            model=self.embedding_deployment_name
        )
        # Convert to numpy array with float32 type, then to list
        vector = np.array(response.data[0].embedding, dtype=np.float32).tolist()
        return vector

    def _count_tokens_in_messages(self, messages: list[dict]) -> int:
        """
        Count how many tokens the `messages` array consumes.
        Each message is a dict with {"role": ..., "content": ...}.
        """
        total = 0
        for msg in messages:
            content = msg.get("content", "")
            total += len(self.tokenizer.encode(content))
        return total

    def _trim_history(
        self,
        messages: list[dict],
        max_budget: int,
        max_response_tokens: int
    ) -> list[dict]:
        """
        Trims the conversation history while preserving the system message and current user message.
        Returns a **new** list of messages.
        """
        if not messages:
            return messages
            
        # Always preserve system message (first) and current user message (last)
        if len(messages) <= 2:
            # If we only have system + user, check if we need to truncate user content
            total_tokens = self._count_tokens_in_messages(messages) + max_response_tokens
            if total_tokens <= max_budget:
                return messages
            else:
                # Truncate user message content if needed
                return self._truncate_user_content(messages, max_budget, max_response_tokens)
        
        system_msg = messages[0] if messages[0].get("role") == "system" else None
        user_msg = messages[-1] if messages[-1].get("role") == "user" else None
        history_msgs = messages[1:-1] if len(messages) > 2 else []
        
        # Try with full history first
        trimmed = messages.copy()
        while len(trimmed) > 2:  # Keep at least system + user
            used_tokens = self._count_tokens_in_messages(trimmed) + max_response_tokens
            if used_tokens <= max_budget:
                break
            # Remove oldest history message (keep system and current user)
            if len(trimmed) > 2:
                trimmed.pop(1)  # Remove first history message
        
        # If still too long, truncate user content
        used_tokens = self._count_tokens_in_messages(trimmed) + max_response_tokens
        if used_tokens > max_budget:
            trimmed = self._truncate_user_content(trimmed, max_budget, max_response_tokens)
            
        return trimmed
    
    def _truncate_user_content(self, messages: list[dict], max_budget: int, max_response_tokens: int) -> list[dict]:
        """
        Truncate the user message content while preserving system message.
        """
        if not messages:
            return messages
            
        result = messages.copy()
        user_msg = result[-1]
        
        # Calculate available tokens for user content
        system_tokens = 0
        if len(result) > 1 and result[0].get("role") == "system":
            system_tokens = len(self.tokenizer.encode(result[0]["content"]))
        
        available_tokens = max_budget - max_response_tokens - system_tokens - 50  # 50 token buffer
        
        if available_tokens > 100:  # Ensure we have meaningful content
            user_content = user_msg["content"]
            # Encode and truncate
            tokens = self.tokenizer.encode(user_content)
            if len(tokens) > available_tokens:
                truncated_tokens = tokens[:available_tokens]
                truncated_content = self.tokenizer.decode(truncated_tokens)
                result[-1] = {**user_msg, "content": truncated_content + "... [Content truncated]"}
        
        return result
    
    def generate_response(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 800,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        mock: bool = False,
        token_budget: int = 2048,
        stream: bool = False
    ):
        """
        If mock=True, immediately return a canned response. Otherwise, call Azure OpenAI.
        If stream=True, returns a generator that yields chunks. Otherwise returns a string.
        """
        if mock:
            logging.info("Mock response triggered")
            # Shortcut to your existing mock logic:
            if stream:
                return self.generate_mock_response_stream(messages)
            else:
                return self.generate_mock_response(messages)

        initial_token_count = self._count_tokens_in_messages(messages)
        logging.info(f"[AzureOpenAIClient] Initial token count before trimming: {initial_token_count}")
        
        try:
            trimmed_messages = self._trim_history(
                messages,
                max_budget=token_budget,
                max_response_tokens=max_tokens
            )

            trimmed_token_count = self._count_tokens_in_messages(trimmed_messages)
            logging.info(f"[AzureOpenAIClient] Token count after trimming: {trimmed_token_count} (reduced by {initial_token_count - trimmed_token_count} tokens)")

            # Real call path
            from openai import AzureOpenAI
            client = AzureOpenAI(
                azure_endpoint=AZURE_OPENAI_ENDPOINT,
                api_key=AZURE_OPENAI_API_KEY,
                api_version=AZURE_OPENAI_API_VERSION
            )

            formatted_messages = []
            for msg in trimmed_messages:
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

            response = client.chat.completions.create(
                model=self.deployment_name,
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                frequency_penalty=frequency_penalty,
                presence_penalty=presence_penalty,
                stream=stream
            )
            
            if stream:
                logging.info(f"Azure OpenAI streaming response initiated")
                return self._process_stream_response(response)
            else:
                logging.info(f"Azure OpenAI response: {response}")
                if hasattr(response, "usage"):
                    usage = response.usage
                    logging.info(
                        f"[AzureOpenAIClient] Token usage - prompt: {usage.prompt_tokens}, "
                        f"completion: {usage.completion_tokens}, total: {usage.total_tokens}"
                    )
                else:
                    logging.warning("[AzureOpenAIClient] No usage data found in response.")

                return response.choices[0].message.content

        except Exception as e:
            logging.error(f"[AzureOpenAIClient] Error calling Azure OpenAI: {e}")
            # If the live call fails, fall back to mock:
            if stream:
                return self.generate_mock_response_stream(messages)
            else:
                return self.generate_mock_response(messages)

    def _process_stream_response(self, stream):
        """
        Process the streaming response and yield content chunks.
        """
        try:
            for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if hasattr(delta, 'content') and delta.content is not None:
                        yield delta.content
        except Exception as e:
            logging.error(f"[AzureOpenAIClient] Error processing stream: {e}")
            yield f"[Error: {str(e)}]"

    def generate_mock_response(self, messages):
        """
        Fallback mock implementation for testing or when API calls fail.
        Simply duplicates the main mock implementation above.
        """
        # Extract the latest user message
        if isinstance(messages[-1], dict):
            latest_msg = messages[-1]["content"]
        else:
            latest_msg = getattr(messages[-1], "content", "")
        
        # Get persona information from system message if available
        persona = "Intermediate"  # Default
        for msg in messages:
            if isinstance(msg, dict) and msg.get("role") == "system":
                content = msg.get("content", "")
                # Check for persona indicators directly in the message
                if "minimal technical knowledge" in content:
                    persona = "Beginner"
                    break
                elif "follow technical instructions with some guidance" in content:
                    persona = "Intermediate"
                    break
                elif "good technical knowledge" in content:
                    persona = "Advanced"
                    break
                elif "deep technical knowledge" in content:
                    persona = "Advanced"
                    break
        
        print(f"Using persona: {persona}")
        
        # Generate mock responses based on keywords in the question
        if "password" in latest_msg.lower():
            if persona == "Beginner":
                return "To reset your password, click on the 'Forgot Password' link on the login page. You'll receive an email with instructions. Let me know if you need more help with any step!"
            elif persona == "Advanced":
                return "To reset your password, access the account management portal and navigate to Security settings. You can either use the 'Forgot Password' feature or, if you're still logged in, change it directly in Security > Password Management."
            else:
                return "You can reset your password through the account management portal. Navigate to Settings > Security > Password Reset."
        
        # Add other keyword responses as in the current implementation
        
        # Generic IT response with follow-up questions
        if persona == "Beginner":
            return "I understand you're having an IT issue. To help you better, could you provide more details about what you're trying to do and what specific error or problem you're encountering? I'll guide you through this step by step."
        elif persona == "Advanced":
            return "To troubleshoot this effectively, I'll need more details about your system configuration and the specific issue you're experiencing. Please provide system specifications, error logs if available, and detailed steps to reproduce the issue for an efficient diagnosis."
        else:
            return "I'd be happy to help with your IT question. Could you provide more specific details about the issue you're experiencing so I can give you the most relevant solution?"

    def generate_mock_response_stream(self, messages):
        """
        Fallback mock implementation for streaming when API calls fail.
        Yields the mock response in chunks.
        """
        mock_response = self.generate_mock_response(messages)
        
        # Split response into words and yield them with small delays to simulate streaming
        import time
        words = mock_response.split()
        current_chunk = ""
        
        for i, word in enumerate(words):
            current_chunk += word + " "
            
            # Yield chunks of 3-5 words
            if (i + 1) % 4 == 0 or i == len(words) - 1:
                yield current_chunk
                current_chunk = ""
                # Small delay to simulate real streaming (remove in production if needed)
                time.sleep(0.05)
import requests
from config import (
    AZURE_SEARCH_ENDPOINT,
    AZURE_SEARCH_KEY,
    AZURE_SEARCH_INDEX_NAME,
    AZURE_SEARCH_CHATMEDIA_INDEX_NAME,
    SEMANTIC_CONFIG_NAME,
    CHATMEDIA_SEMANTIC_CONFIG_NAME,
    AZURE_SEARCH_API_VERSION
)
import config
import logging
class AzureSearchClient:
    def __init__(self):
        self.endpoint = AZURE_SEARCH_ENDPOINT
        self.api_key = AZURE_SEARCH_KEY
        self.index = AZURE_SEARCH_INDEX_NAME
        self.chatmedia_index = AZURE_SEARCH_CHATMEDIA_INDEX_NAME
        self.semantic_config = SEMANTIC_CONFIG_NAME
        self.chatmedia_semantic_config = CHATMEDIA_SEMANTIC_CONFIG_NAME
        self.api_version = AZURE_SEARCH_API_VERSION

    def search_semantic(self, query: str, top: int = 3) -> dict:
        """
        Perform a semantic search against the Azure Cognitive Search index.
        Returns the raw JSON response.
        """
        url = f"{self.endpoint}/indexes/{self.index}/docs/search?api-version={self.api_version}"
        payload = {
            "search": query,
            "queryType": "semantic",
            "semanticConfiguration": self.semantic_config,
            "captions": "extractive|highlight-true",
            "answers": "extractive|count-3",
            "queryLanguage": "en-us",
            "top": top,
            "select": "*"
        }
        headers = {"api-key": self.api_key, "Content-Type": "application/json"}
        response = requests.post(url, headers=headers, json=payload)
        if not response.ok:
            print("Azure error:", response.status_code, response.text)
        response.raise_for_status()
        return response.json()

    def search_chatmedia_semantic(self, query: str, session_id: str = None, top: int = 3) -> dict:
        """
        Perform a semantic search against the chatmedia index.
        Optionally filter by session_id to get files from specific chat sessions.
        Returns the raw JSON response.
        """
        url = f"{self.endpoint}/indexes/{self.chatmedia_index}/docs/search?api-version={self.api_version}"
        
        # Build search query with session filter if provided
        search_text = query
        filter_clause = None
        if session_id:
            filter_clause = f"SessionID eq '{session_id}'"
        
        payload = {
            "search": search_text,
            "queryType": "semantic",
            "semanticConfiguration": self.chatmedia_semantic_config,
            "captions": "extractive|highlight-true",
            "answers": "extractive|count-3",
            "queryLanguage": "en-us",
            "top": top,
            "select": "FileName,Content,SessionID,MediaID,ChunkID,"
        }
        
        if filter_clause:
            payload["filter"] = filter_clause
        
        headers = {"api-key": self.api_key, "Content-Type": "application/json"}
        response = requests.post(url, headers=headers, json=payload)
        if not response.ok:
            print("Azure chatmedia search error:", response.status_code, response.text)
        response.raise_for_status()
        return response.json()

    def search_combined(self, query: str, session_id: str = None, top_general: int = 2, top_chatmedia: int = 2) -> dict:
        """
        Perform semantic search against both the general index and chatmedia index.
        Combines results and returns them in a unified format.
        """
        results = {
            "general": {"value": []},
            "chatmedia": {"value": []},
            "combined_value": []
        }
        
        try:
            # Search general documentation
            general_results = self.search_semantic(query, top=top_general)
            results["general"] = general_results
            
            # Add source type to general results
            for doc in general_results.get("value", []):
                doc["source_type"] = "documentation"
                results["combined_value"].append(doc)
        except Exception as e:
            logging.error(f"Error searching general index: {e}")
        
        try:
            # Search chatmedia (uploaded files)
            chatmedia_results = self.search_chatmedia_semantic(query, session_id, top=top_chatmedia)
            results["chatmedia"] = chatmedia_results
            
            # Add source type to chatmedia results
            for doc in chatmedia_results.get("value", []):
                doc["source_type"] = "uploaded_file"
                results["combined_value"].append(doc)
        except Exception as e:
            logging.error(f"Error searching chatmedia index: {e}")
        
        return results
import os
import json
import logging
import base64
import azure.functions as func
from azure.storage.blob import BlobClient
from azure.search.documents import SearchClient
from azure.core.credentials import AzureKeyCredential
from openai import AzureOpenAI
import tiktoken
import numpy as np
import docx
import fitz

# Configuration from environment variables
MOCK_EMBEDDINGS = os.getenv("MOCK_EMBEDDINGS", "false").lower() == "true"
SKIP_SEARCH_UPLOAD = os.getenv("SKIP_SEARCH_UPLOAD", "false").lower() == "true"

# Configure OpenAI client
openai_client = AzureOpenAI(
    azure_endpoint=os.getenv("OPENAI_API_BASE"),
    api_key=os.getenv("OPENAI_API_KEY"),
    api_version=os.getenv("OPENAI_API_VERSION", "2024-02-15-preview")
)

# Configure Search client
search_client = SearchClient(
    endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
    index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
    credential=AzureKeyCredential(os.getenv("AZURE_SEARCH_KEY"))
)

def get_text_chunks(text: str, max_tokens: int = 4000) -> list[str]:
    """Split a text into chunks of a maximum number of tokens."""
    tokenizer = tiktoken.get_encoding("cl100k_base")
    tokens = tokenizer.encode(text)
    
    chunks = []
    current_chunk_tokens = []
    current_chunk_len = 0
    
    for token in tokens:
        if current_chunk_len + 1 > max_tokens:
            # Decode and validate chunk size before adding
            chunk_text = tokenizer.decode(current_chunk_tokens)
            
            # Ensure chunk is under Azure Search's byte limit (32KB)
            # Leave some buffer for safety - use 30KB limit
            while len(chunk_text.encode('utf-8')) > 30000 and current_chunk_tokens:
                # Remove tokens from the end until we're under the limit
                current_chunk_tokens.pop()
                chunk_text = tokenizer.decode(current_chunk_tokens)
            
            if chunk_text.strip():  # Only add non-empty chunks
                chunks.append(chunk_text)
            
            current_chunk_tokens = []
            current_chunk_len = 0
        
        current_chunk_tokens.append(token)
        current_chunk_len += 1
        
    if current_chunk_tokens:
        chunk_text = tokenizer.decode(current_chunk_tokens)
        # Final validation for the last chunk
        while len(chunk_text.encode('utf-8')) > 30000 and current_chunk_tokens:
            current_chunk_tokens.pop()
            chunk_text = tokenizer.decode(current_chunk_tokens)
        
        if chunk_text.strip():
            chunks.append(chunk_text)
        
    return chunks

def extract_text(data: bytes, ext: str) -> str:
    """Extract text from blob data."""

    try:
        if ext == "pdf":
            text = extract_pdf(data)
            if text.strip():  # Only return if we got actual text
                return text
            else:
                logging.error("❌ PDF text extraction returned empty result")
                return ""
        elif ext == "docx":
            text = extract_docx(data)
            if text.strip():  # Only return if we got actual text
                return text
            else:
                logging.error("❌ DOCX text extraction returned empty result")
                return ""
        elif ext in ["txt", "text"]:
            # Only decode as UTF-8 for actual text files
            return data.decode("utf-8", errors="ignore")
        else:
            logging.error(f"❌ Unsupported file type: {ext}")
            return ""
    except Exception as e:
        logging.error(f"❌ Failed to extract text from {ext} file: {e}", exc_info=True)
        return ""
    
def extract_pdf(data: bytes) -> str:
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            text_parts = []
            for page_num, page in enumerate(doc):
                page_text = page.get_text()
                # Log sample of each page for debugging
                logging.info(f"Page {page_num + 1} sample (first 100 chars): {repr(page_text[:100])}")
                text_parts.append(page_text)
            
            full_text = "\n".join(text_parts)
            
            # Clean the text - remove null bytes and other problematic characters
            full_text = full_text.replace('\x00', '')  # Remove null bytes
            full_text = ''.join(char for char in full_text if char.isprintable() or char.isspace())
            
            logging.info(f"Extracted {len(full_text)} total characters from PDF")
            logging.info(f"First 200 chars of cleaned text: {repr(full_text[:200])}")
            
            return full_text
    except Exception as e:
        logging.error(f"❌ PDF extraction failed: {e}", exc_info=True)
        return ""
    
def extract_docx(data: bytes) -> str:
    from io import BytesIO
    try:
        document = docx.Document(BytesIO(data))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    except Exception as e:
        logging.warning(f"⚠️ DOCX extraction failed: {e}")
        return ""

def main(azqueue: str):
    """Main function to process queue messages."""
    try:
        # Get and decode the message
        raw = azqueue.strip()
        logging.info(f"Raw message: {raw}")
        
        # Try to parse as JSON first, then fall back to Base64 decoding
        try:
            payload = json.loads(raw)
            logging.info(f"Parsed as direct JSON: {payload}")
        except json.JSONDecodeError:
            try:
                # Fall back to Base64 decoding
                decoded = base64.b64decode(raw).decode("utf-8")
                logging.info(f"Decoded from Base64: {decoded}")
                payload = json.loads(decoded)
            except Exception as decode_error:
                logging.error(f"❌ Failed to decode message as JSON or Base64: {decode_error}")
                return

        # Extract message data
        sid = payload["sid"]
        media_id = payload["mediaId"]
        file_name = payload.get("fileName", f"{media_id}.bin")
        
        logging.info(f"🔄 Processing Session={sid}, Media={media_id}, File={file_name}")

        # 1. Download blob
        ext = file_name.rsplit(".", 1)[-1] if "." in file_name else "bin"
        blob_name = f"{sid}/raw_{media_id}.{ext}"
        
        blob_client = BlobClient.from_connection_string(
            conn_str=os.getenv("jopaml6129815934_STORAGE"),
            container_name=os.getenv("AZURE_BLOB_CONTAINER_CHAT_MEDIA", "chat-media"),
            blob_name=blob_name
        )
        
        try:
            logging.info(f"Downloading blob: {blob_name}")
            data = blob_client.download_blob().readall()
            logging.info(f"Downloaded {len(data)} bytes")
        except Exception as e:
            logging.error(f"❌ Download failed for {blob_name}: {e}")
            return

        # 2. Extract text
        text = extract_text(data, ext)
        if not text.strip():
            logging.error("❌ No text extracted; aborting")
            return
        
        # Safety check: make sure we're not about to index binary data
        if text.startswith('%PDF') or text.startswith('PK'):  # PDF or ZIP/DOCX headers
            logging.error("❌ Extracted 'text' appears to be binary data; aborting")
            logging.error(f"Text preview: {repr(text[:100])}")
            return
        
        logging.info(f"ℹ️ ⛏️ Extracted {len(text)} characters of text")
        
        # Log a sample of the extracted text for debugging
        logging.info(f"Sample of extracted text (first 300 chars): {repr(text[:300])}")
        
        # Check for binary content
        non_printable_count = sum(1 for c in text if not (c.isprintable() or c.isspace()))
        if non_printable_count > len(text) * 0.1:  # More than 10% non-printable
            logging.error(f"❌ Too many non-printable characters ({non_printable_count}/{len(text)}); aborting")
            return
        
        if non_printable_count > 0:
            logging.warning(f"⚠️ Found {non_printable_count} non-printable characters in extracted text")

        # 3. Get embedding for each chunk and prepare for upload
        try:
            if MOCK_EMBEDDINGS:
                logging.info("ℹ️ 🔧 Mocking embedding for testing...")
                # For mock, we'll just create one doc with the full text
                documents = [{
                    "id": media_id,
                    "MediaID": media_id,
                    "ChunkID": 0,
                    "BlobName": blob_name,
                    "SessionID": sid,
                    "FileName": file_name,
                    "Content": text,
                    "ContentVector": [0.0] * 1536
                }]
            else:
                logging.info("ℹ️ ⚙️ Generating embeddings for text chunks...")
                
                text_chunks = get_text_chunks(text)
                documents = []
                
                for i, chunk in enumerate(text_chunks):
                    logging.info(f"ℹ️ ⚙️ Processing chunk {i+1}/{len(text_chunks)}")
                    
                    # Validate chunk size before processing
                    chunk_size_bytes = len(chunk.encode('utf-8'))
                    if chunk_size_bytes > 30000:  # 30KB safety limit
                        logging.warning(f"⚠️ Chunk {i+1} is {chunk_size_bytes} bytes, truncating...")
                        # Truncate the chunk to fit within the limit
                        chunk = chunk.encode('utf-8')[:30000].decode('utf-8', errors='ignore')
                        logging.info(f"Truncated chunk {i+1} to {len(chunk.encode('utf-8'))} bytes")
                    
                    # Log chunk content for debugging
                    logging.info(f"Chunk {i+1} preview (first 100 chars): {repr(chunk[:100])}")
                    logging.info(f"Chunk {i+1} size: {len(chunk.encode('utf-8'))} bytes")
                    
                    response = openai_client.embeddings.create(
                        model="embedding3",
                        input=chunk
                    )
                    vector = response.data[0].embedding
                    
                    # Create a unique document for each chunk
                    chunk_doc = {
                        "id": f"{media_id}_{i}",
                        "MediaID": media_id,
                        "ChunkID": i,
                        "BlobName": blob_name,
                        "SessionID": sid,
                        "FileName": file_name,
                        "Content": chunk,
                        "ContentVector": vector
                    }
                    documents.append(chunk_doc)
                    
                    # Log what we're about to index
                    logging.info(f"Document {i+1} Content preview: {repr(chunk_doc['Content'][:100])}")
                    logging.info(f"Document {i+1} final size: {len(chunk_doc['Content'].encode('utf-8'))} bytes")
                
            logging.info(f"ℹ️ 🍕 Generated {len(documents)} chunk documents for indexing")
        except Exception as e:
            logging.error(f"❌ Embedding or chunking error: {e}")
            return

        # 4. Upload to search index
        if not documents:
            logging.warning("⚠️ No documents were generated for indexing.")
            return
            
        if SKIP_SEARCH_UPLOAD:
            logging.info("ℹ️ 🚫 Skipping search index upload (SKIP_SEARCH_UPLOAD=true)")
            return
            
        try:
            logging.info(f"ℹ️ 📤 Uploading {len(documents)} documents to search index...")
            result = search_client.upload_documents(documents=documents)
            
            # Check the status of all uploads
            succeeded = all(r.succeeded for r in result)
            
            if succeeded:
                logging.info(f"ℹ️ ✅ Successfully indexed all {len(documents)} chunks for {blob_name}")
            else:
                # Log errors for failed uploads
                for i, res in enumerate(result):
                    if not res.succeeded:
                        logging.error(f"❌ Indexing failed for chunk {i}: {res.error_message}")
        except Exception as e:
            logging.error(f"❌ Search upload error: {e}")

    except Exception as e:
        logging.error(f"❌ Function execution failed: {e}", exc_info=True)
        raise  # Re-raise to ensure the function fails properly

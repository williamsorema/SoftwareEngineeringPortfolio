from flask import Blueprint, request, jsonify, Response
# from services.ai_service import AIService  # Old service
from services.ai_service_v2 import get_ai_service
from services.chat_service import ChatService
from services.upload_service import upload_service
from services.file_processor import file_processor
from models.chat_session import ChatSession
from models.chat_media import ChatMedia
from datetime import datetime
from run import sql_service
import logging
import requests
import json
import time
from config import AZURE_SEARCH_ENDPOINT, AZURE_SEARCH_KEY, AZURE_SEARCH_INDEX_NAME, AZURE_SEARCH_API_VERSION

# Import evaluation logging infrastructure
from services.rag_logger import (
    get_rag_logger, 
    ChatbotRequestMetrics, 
    ChatbotResponseMetrics, 
    ChatbotConversationMetrics,
    create_chatbot_operation_id,
    hash_question
)

ai_bp = Blueprint("ask", __name__, url_prefix="/api")
# ai_service = AIService()  # Old service - Create a single instance to be used across routes
ai_service = get_ai_service()  # New service - Create a single instance to be used across routes
chat_service = ChatService()  # Create a single instance to be used across routes

# Initialize evaluation logger
eval_logger = get_rag_logger()

@ai_bp.route("/<session_id>/ask", methods=["POST"])
def ask(session_id):
    # Start timing for performance tracking
    request_start_time = time.time()
    operation_id = create_chatbot_operation_id(session_id)
    
    # Handle both JSON and form data (for file uploads)
    if request.content_type and 'multipart/form-data' in request.content_type:
        # Form data with potential file upload
        data = request.form.to_dict()
        file = request.files.get('file')
    else:
        # JSON data
        data = request.get_json() or {}
        file = None
    
    question = data.get("question")
    user_id = data.get("user_id")
    
    # Handle mock flag properly for both JSON and form data
    mock_value = data.get("mock", False)
    if isinstance(mock_value, str):
        # Form data - convert string to boolean
        mock_flag = mock_value.lower() in ('true', '1', 'yes', 'on')
    else:
        # JSON data - direct boolean conversion
        mock_flag = bool(mock_value)
    
    # Handle stream flag properly for both JSON and form data
    stream_value = data.get("stream", False)
    if isinstance(stream_value, str):
        # Form data - convert string to boolean
        stream_flag = stream_value.lower() in ('true', '1', 'yes', 'on')
    else:
        # JSON data - direct boolean conversion
        stream_flag = bool(stream_value)
    
    include_files = data.get("include_files", "auto")  # "auto", "true", "false"
    
    # Create and log request metrics for evaluation
    try:
        conversation_history = chat_service.get_conversation_history(session_id)
        persona = chat_service.get_user_persona(user_id) if user_id else None
        learning_style = chat_service.get_user_learning_style(user_id) if user_id else None
    except Exception:
        conversation_history = []
        persona = None
        learning_style = None
    
    request_metrics = ChatbotRequestMetrics(
        endpoint=f"/{session_id}/ask",
        user_id=user_id or "unknown",
        session_id=session_id,
        question_hash=hash_question(question) if question else "missing",
        has_file_upload=bool(file and file.filename),
        file_content_length=file.content_length or 0 if file else 0,
        file_type=file.mimetype if file else None,
        stream_mode=stream_flag,
        mock_mode=mock_flag,
        persona=persona,
        learning_style=learning_style,
        conversation_history_length=len(conversation_history)
    )
    
    # Log the request
    eval_logger.log_chatbot_request(request_metrics)
    
    if not question or not user_id:
        # Log validation error
        eval_logger.log_ai_service_error(
            "ValidationError", 
            "Missing 'question' or 'user_id'",
            {"question_provided": bool(question), "user_id_provided": bool(user_id)},
            session_id, user_id or "unknown", operation_id
        )
        return jsonify({"error": "Missing 'question' or 'user_id'"}), 400
    
    # Handle file upload if present
    uploaded_file_info = None
    immediate_file_content = None
    
    if file and file.filename:
        try:
            # Extract file content immediately for same-request analysis
            file_content = file_processor.extract_text_content(file, file.filename)
            
            # Upload the file and enqueue for processing (for future use)
            blob_url, filename, blob_path, media_id = upload_service.upload_file_and_enqueue(
                file, session_id, question
            )
            
            # Create ChatMedia record immediately so foreign key constraint is satisfied
            db = sql_service.SessionLocal()
            try:
                new_media = ChatMedia(
                    MediaID=media_id,
                    SessionID=session_id,
                    MessageIndex=0,  # Default value, can be updated later if needed
                    BlobPath=blob_path,
                    FileName=filename,
                    ContentType=file.mimetype or 'application/octet-stream',
                    UploadedAt=datetime.utcnow(),
                    State='raw',
                    FileSizeBytes=file.content_length or 0,
                    UserQuestion=question,
                    EmbeddingId=None
                )
                db.add(new_media)
                db.commit()
            except Exception as db_error:
                db.rollback()
                logging.error(f"Failed to create ChatMedia record: {db_error}")
                raise
            finally:
                db.close()
            
            uploaded_file_info = {
                "media_id": media_id,
                "filename": filename,
                "blob_path": blob_path
            }
            
            # Prepare immediate file content for AI analysis
            immediate_file_content = {
                "filename": filename,
                "content": file_content,
                "user_question": question,
                "session_id": session_id,
                "media_id": media_id
            }
            
            summary = file_processor.get_file_summary(filename, file_content)
            logging.info(f"File processed for immediate analysis: {summary}")
            
        except Exception as e:
            logging.error(f"File upload failed: {e}")
            return jsonify({"error": f"File upload failed: {str(e)}"}), 500
    
    # Determine whether to include file search
    should_include_files = False
    if include_files == "true":
        should_include_files = True
    elif include_files == "auto":
        # Auto-detect: include files if there's an uploaded file or if there are existing files in session
        should_include_files = bool(uploaded_file_info) or chat_service.session_has_files(session_id)
    # If include_files == "false", should_include_files remains False
    
    try:
        # Conversation history is handled by chat_service.process_user_message
        
        # Note: User preferences already retrieved above for logging
        
        # Debug logging (remove in production)
        if immediate_file_content:
            logging.debug(f"File upload: {immediate_file_content.get('filename')} ({len(immediate_file_content.get('content', ''))} chars)")
        
        # Process the user message with file context
        ai_start_time = time.time()
        result = chat_service.process_user_message(
            user_id=user_id,
            session_id=session_id,
            user_msg=question,
            include_files=should_include_files,  # Pass the file search preference
            immediate_file_content=immediate_file_content,  # Pass immediate file content
            mock=mock_flag,
            stream=stream_flag  # Pass the stream flag
        )
        ai_end_time = time.time()
        ai_latency_ms = (ai_end_time - ai_start_time) * 1000
        
        # Create response metrics
        response_metrics = ChatbotResponseMetrics(
            response_type="streaming" if stream_flag else "sync",
            generation_latency_ms=ai_latency_ms,
            temperature_used=result.get("temperature", 0.0),
            temperature_reasoning=result.get("temperature_reasoning", ""),
            uncertainty_detected=result.get("uncertainty_detected", False),
            follow_up_generated=bool(result.get("follow_up_questions")),
            model_used=result.get("model_used", "unknown")
        )
        
        # Log response metrics
        eval_logger.log_chatbot_response(response_metrics, session_id, user_id)
        
        # Handle streaming response
        if stream_flag:
            async def generate_stream():
                # First yield session metadata
                metadata = {
                    "sessionId": result.get("sessionId"),
                    "persona": result.get("persona"),
                    "meta": result.get("meta")
                }
                if uploaded_file_info:
                    metadata["uploaded_file"] = uploaded_file_info
                    metadata["message"] = "File uploaded and analyzed immediately. The file is also being indexed for future questions."
                
                # Yield metadata as first chunk
                yield f"data: {json.dumps(metadata)}\n\n"
                
                # Then yield the streaming answer
                answer_stream = result.get("answer")
                if hasattr(answer_stream, '__aiter__'):
                    # It's an async generator/iterator from streaming
                    async for chunk in answer_stream:
                        if chunk:  # Only yield non-empty chunks
                            yield f"data: {json.dumps({'content': chunk})}\n\n"
                elif hasattr(answer_stream, '__iter__'):
                    # It's a regular generator/iterator from streaming
                    for chunk in answer_stream:
                        if chunk:  # Only yield non-empty chunks
                            yield f"data: {json.dumps({'content': chunk})}\n\n"
                else:
                    # It's a regular string (fallback)
                    yield f"data: {json.dumps({'content': str(answer_stream)})}\n\n"
                
                # End the stream
                yield "data: [DONE]\n\n"
            
            # Convert async generator to sync generator for Flask
            def sync_wrapper():
                import asyncio
                async_gen = generate_stream()
                
                # Run in existing event loop or create new one
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                
                async def consume_async():
                    async for chunk in async_gen:
                        yield chunk
                
                # Convert async generator to sync
                async_iter = consume_async()
                while True:
                    try:
                        chunk = loop.run_until_complete(async_iter.__anext__())
                        yield chunk
                    except StopAsyncIteration:
                        break
            
            # Update response metrics for streaming
            response_metrics.response_length = len(str(result.get("answer", "")))
            
            # Log complete conversation for streaming
            request_end_time = time.time()
            total_latency_ms = (request_end_time - request_start_time) * 1000
            
            conversation_metrics = ChatbotConversationMetrics(
                session_id=session_id,
                user_id=user_id,
                operation_id=operation_id,
                question=question,
                request_metrics=request_metrics,
                response_metrics=response_metrics,
                total_latency_ms=total_latency_ms
            )
            eval_logger.log_complete_conversation(conversation_metrics)
            
            return Response(
                sync_wrapper(),
                mimetype='text/plain',
                headers={
                    'Cache-Control': 'no-cache',
                    'Connection': 'keep-alive',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Cache-Control'
                }
            )
        else:
            # Regular JSON response
            # Add file upload info to response if applicable
            if uploaded_file_info:
                result["uploaded_file"] = uploaded_file_info
                if immediate_file_content:
                    result["message"] = "File uploaded and analyzed immediately. The file is also being indexed for future questions."
                else:
                    result["message"] = "File uploaded and is being processed. It will be available for analysis in ~1-2 minutes."
            
            # Update response metrics for sync response
            response_metrics.response_length = len(str(result.get("answer", "")))
            
            # Log complete conversation for sync response
            request_end_time = time.time()
            total_latency_ms = (request_end_time - request_start_time) * 1000
            
            conversation_metrics = ChatbotConversationMetrics(
                session_id=session_id,
                user_id=user_id,
                operation_id=operation_id,
                question=question,
                request_metrics=request_metrics,
                response_metrics=response_metrics,
                total_latency_ms=total_latency_ms
            )
            eval_logger.log_complete_conversation(conversation_metrics)
            
            # Return the exact same structure as the original chat route
            return jsonify(result), 200
        
    except ValueError as ve:
        # Log validation error
        eval_logger.log_ai_service_error(
            "ValueError", 
            str(ve),
            {"endpoint": f"/{session_id}/ask", "request_data": str(data)},
            session_id, user_id or "unknown", operation_id
        )
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        # Log internal error
        eval_logger.log_ai_service_error(
            "InternalError", 
            str(e),
            {"endpoint": f"/{session_id}/ask", "request_data": str(data), "exception_type": type(e).__name__},
            session_id, user_id or "unknown", operation_id
        )
        logging.error(f"Internal error in ask endpoint: {e}")
        return jsonify({"error": f"Internal error: {e}"}), 500

@ai_bp.route("/test/search/<session_id>", methods=["POST"])
def test_file_search(session_id):
    """
    Test endpoint to verify file search integration
    """
    data = request.get_json() or {}
    query = data.get("query", "test")
    
    try:
        # Test the combined search directly
        results = ai_service.search_client.search_combined(query, session_id=session_id)
        
        # Count results by type
        general_count = len(results.get("general", {}).get("value", []))
        chatmedia_count = len(results.get("chatmedia", {}).get("value", []))
        combined_count = len(results.get("combined_value", []))
        
        return jsonify({
            "query": query,
            "session_id": session_id,
            "results_summary": {
                "general_docs": general_count,
                "uploaded_files": chatmedia_count,
                "total_combined": combined_count
            },
            "raw_results": results
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Search test failed: {e}"}), 500

@ai_bp.route("/debug/search", methods=["POST"])
def debug_search():
    """
    Debug endpoint to inspect raw search results
    """
    data = request.get_json() or {}
    query = data.get("query", "email encryption key")
    
    try:
        # Test both search methods
        semantic_results = ai_service.search_client.search_semantic(query, top=5)
        
        # Also test a simple search without semantic features
        simple_search_url = f"{AZURE_SEARCH_ENDPOINT}/indexes/{AZURE_SEARCH_INDEX_NAME}/docs/search?api-version={AZURE_SEARCH_API_VERSION}"
        simple_payload = {
            "search": query,
            "top": 5,
            "select": "*"  # Get all fields
        }
        headers = {"api-key": AZURE_SEARCH_KEY, "Content-Type": "application/json"}
        simple_response = requests.post(simple_search_url, headers=headers, json=simple_payload)
        simple_results = simple_response.json() if simple_response.ok else {"error": "Simple search failed"}
        
        return jsonify({
            "query": query,
            "semantic_search": {
                "count": len(semantic_results.get("value", [])),
                "results": semantic_results
            },
            "simple_search": {
                "count": len(simple_results.get("value", [])),
                "results": simple_results
            }
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Debug search failed: {e}"}), 500

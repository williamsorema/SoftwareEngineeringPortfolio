from flask import Blueprint, request, jsonify, Response
from services.chat_service import ChatService
import json

chat_service = ChatService()

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")

@chat_bp.route("/save", methods=["POST"])
def save_chat():
    data = request.get_json()
    user_id = data.get("UserID")
    user_msg = data.get("UserMessage")
    bot_response = data.get("BotResponse")
    session_id = data.get("SessionID")
    
    try:
        session_id = chat_service.save_chat_message(user_id, user_msg, bot_response, session_id)
        return jsonify({"SessionID": session_id}), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@chat_bp.route("/message", methods=["POST"])
def post_message():
    data       = request.get_json()
    user_id    = data.get("userId")
    session_id = data.get("sessionId")   # may be None
    content    = data.get("content")
    
    # Handle stream flag
    stream_flag = bool(data.get("stream", False))

    if not user_id or not content:
        return jsonify({"error": "Missing userId or content"}), 400

    try:
        result = chat_service.process_user_message(user_id, session_id, content, stream=stream_flag)
        
        # Handle streaming response
        if stream_flag:
            async def generate_stream():
                # First yield session metadata
                metadata = {
                    "sessionId": result.get("sessionId"),
                    "persona": result.get("persona"),
                    "meta": result.get("meta")
                }
                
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
            return jsonify(result), 200
            
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@chat_bp.route("/session", methods=["POST"])
def new_session():
    data    = request.get_json()
    user_id = data.get("userId")
    if not user_id:
        return jsonify({"error": "Missing userId"}), 400

    try:
        session_id = chat_service.create_empty_session(user_id)
        return jsonify({"sessionId": session_id}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/sessions/<user_id>", methods=["GET"])
def get_sessions(user_id):
    try:
        sessions = chat_service.get_user_sessions(user_id)
        return jsonify(sessions), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/history/<session_id>", methods=["GET"])
def get_history(session_id):
    try:
        messages = chat_service.get_session_history(session_id)
        return jsonify(messages), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/history/<session_id>/paginated", methods=["GET"])
def get_history_paginated(session_id):
    """
    Get paginated chat history for a session.
    Query parameters:
        - page: Page number (0-based, default: 0)
        - limit: Messages per page (default: 20, max: 100)
    """
    try:
        # Get query parameters
        page = request.args.get('page', 0, type=int)
        limit = request.args.get('limit', 20, type=int)
        
        # Validate parameters
        if page < 0:
            page = 0
        if limit <= 0:
            limit = 20
        if limit > 100:
            limit = 100
            
        result = chat_service.get_session_history_paginated(session_id, page, limit)
        return jsonify(result), 200
        
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/session/<session_id>/rename", methods=["PUT"])
def rename_session(session_id):
    """
    Rename a chat session.
    Expected JSON body: {"title": "New Session Title", "userId": "user123"}
    """
    data = request.get_json()
    new_title = data.get("title")
    user_id = data.get("userId")  # Optional for authorization check
    
    if not new_title:
        return jsonify({"error": "Missing title"}), 400
    
    try:
        result = chat_service.rename_session(session_id, new_title, user_id)
        return jsonify({
            "success": True,
            "message": "Session renamed successfully",
            "session": result
        }), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/session/<session_id>", methods=["DELETE"])
def delete_session(session_id):
    """
    Delete only the chat session (does NOT delete related chat logs or media files).
    Optional JSON body: {"userId": "user123"} for authorization check
    """
    data = request.get_json() if request.get_json() else {}
    user_id = data.get("userId")
    try:
        success = chat_service.delete_session(session_id, user_id)
        if success:
            return jsonify({
                "success": True,
                "message": "Session deleted successfully"
            }), 200
        else:
            return jsonify({"error": "Failed to delete session"}), 500
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500
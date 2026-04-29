from flask import Blueprint, request, jsonify
from services.upload_service import upload_service
from models.chat_media import ChatMedia
from run import sql_service
from sqlalchemy.exc import SQLAlchemyError
import uuid
from datetime import datetime
import json
import logging
from clients.azure_search import AzureSearchClient

chat_media_bp = Blueprint('chat_media', __name__, url_prefix='/api/chat_media')

@chat_media_bp.route('/<sessionId>/upload', methods=['POST'])
def upload_chat_media(sessionId):
    """
    Upload a file to Azure Blob Storage and save metadata to ChatMedia table.
    This endpoint now uses the upload_service to also enqueue the processing task.
    
    Expected form data:
    - file: The file to upload
    - messageIndex: The message index in the session
    - question: The user's question
    
    Returns:
    - JSON response with upload status and media metadata
    """
    file = request.files.get('file')
    message_index = request.form.get('messageIndex')
    question = request.form.get('question')

    if not file:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    
    if not sessionId:
        return jsonify({'success': False, 'error': 'Missing sessionId'}), 400
    
    if message_index is None:
        return jsonify({'success': False, 'error': 'Missing messageIndex'}), 400

    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400

    session = sql_service.SessionLocal()
    try:
        try:
            message_index = int(message_index)
        except ValueError:
            return jsonify({'success': False, 'error': 'messageIndex must be a valid integer'}), 400

        # Upload file and enqueue for processing
        blob_url, filename, blob_path, media_id = upload_service.upload_file_and_enqueue(file, sessionId, question)

        # Save metadata to database
        new_entry = ChatMedia(
            MediaID=media_id,
            SessionID=sessionId,
            MessageIndex=message_index,
            BlobPath=blob_path,
            FileName=filename,
            ContentType=file.mimetype or 'application/octet-stream',
            UploadedAt=datetime.utcnow(),
            State='raw',
            FileSizeBytes=file.content_length,
            UserQuestion=question,
            EmbeddingId=None
        )
        # TODO: Add functional embeddingId generation

        session.add(new_entry)
        session.commit()

        return jsonify({
            'success': True,
            'message': 'File uploaded and enqueued for processing.',
            'data': {
                'mediaId': new_entry.MediaID,
                'fileName': filename,
                'sessionId': sessionId,
                'messageIndex': message_index,
                'contentType': new_entry.ContentType,
                'state': 'raw'
            }
        }), 201

    except ValueError as e:
        session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 400

    except SQLAlchemyError as e:
        session.rollback()
        logging.error(f"Database error during media upload: {e}")
        return jsonify({'success': False, 'error': 'Database error occurred'}), 500

    except Exception as e:
        session.rollback()
        logging.error(f"An unexpected error occurred during upload: {e}")
        return jsonify({'success': False, 'error': f'Upload failed: {str(e)}'}), 500
    
    finally:
        session.close()


@chat_media_bp.route('/session/<session_id>', methods=['GET'])
def get_session_media(session_id):
    """
    Get all media files for a specific session.
    
    Args:
        session_id: The chat session ID
    
    Returns:
        JSON response with list of media files
    """
    session = sql_service.SessionLocal()
    try:
        media_files = session.query(ChatMedia).filter(
            ChatMedia.SessionID == session_id
        ).order_by(ChatMedia.MessageIndex).all()

        files_data = []
        for media in media_files:
            files_data.append({
                'mediaId': media.MediaID,
                'sessionId': media.SessionID,
                'messageIndex': media.MessageIndex,
                'blobPath': media.BlobPath,
                'fileName': media.FileName,
                'contentType': media.ContentType,
                'uploadedAt': media.UploadedAt.isoformat() if media.UploadedAt else None
            })

        return jsonify({
            'success': True,
            'data': files_data
        }), 200

    except Exception as e:
        logging.error(f"Error getting session media: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500
    
    finally:
        session.close()
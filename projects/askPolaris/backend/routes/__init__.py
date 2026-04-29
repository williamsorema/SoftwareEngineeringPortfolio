from .api import api_bp
from .ai_routes import ai_bp
from .auth_routes import login_bp
from .chat_routes import chat_bp
from .prompt_routes import prompt_bp
from .ticket_routes import ticket_escalate_bp
from .comfort_routes import comfort_bp
from .device_routes import device_bp
from .chat_media_routes import chat_media_bp

__all__ = [
    'api_bp',
    'ai_bp',
    'login_bp',
    'chat_bp',
    'prompt_bp',
    'ticket_escalate_bp',
    'comfort_bp',
    'device_bp',
    'chat_media_bp'
]
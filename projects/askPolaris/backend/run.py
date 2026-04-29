from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
import config

load_dotenv()

# Import Azure service classes
from clients.azure_sql import AzureSQLClient
from clients.azure_blob import AzureBlobClient
from clients.azure_search import AzureSearchClient
from clients.azure_openai import AzureOpenAIClient

# Azure services with proper config
sql_service = AzureSQLClient(
    connection_string=config.AZURE_SQL_CONNECTION_STRING
)
sql_service.connect()

blob_service = AzureBlobClient(
    connection_string=config.AZURE_STORAGE_CONNECTION_STRING,
    container_name=config.AZURE_BLOB_CONTAINER_USERHELP
)

search_service = AzureSearchClient()
openai_service = AzureOpenAIClient()

def create_app():
    app = Flask(__name__)
    CORS(app)

    #blueprints
    from routes.api import api_bp
    app.register_blueprint(api_bp)

    from routes.ai_routes import ai_bp
    app.register_blueprint(ai_bp)

    from routes.auth_routes import login_bp
    app.register_blueprint(login_bp)
    
    from routes.chat_routes import chat_bp
    app.register_blueprint(chat_bp)
    
    from routes.wizard_routes import wizard_bp
    app.register_blueprint(wizard_bp)

    from routes.prompt_routes import prompt_bp
    app.register_blueprint(prompt_bp)

    from routes.ticket_routes import ticket_escalate_bp
    app.register_blueprint(ticket_escalate_bp)
    
    from routes.device_routes import device_bp
    app.register_blueprint(device_bp)
    
    from routes.comfort_routes import comfort_bp
    app.register_blueprint(comfort_bp)

    
    from routes.profile_pictures_routes import bp as profile_pictures_bp
    app.register_blueprint(profile_pictures_bp)

    from routes.chat_media_routes import chat_media_bp
    app.register_blueprint(chat_media_bp)
    
    from routes.software_routes import software_bp
    app.register_blueprint(software_bp)

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=config.DEBUG, port=config.PORT)


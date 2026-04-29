# askorb
This tool will have impact at each different level, starting with the individual Guardian, and continuing through the Crew, Team, Force Package, Flight, Squadron, Delta, and FIELDCOM levels, up to and including the 
most senior leadership levels, across the USSF.

# ASKORB Project

A full-stack project with a Flask backend and React frontend that integrates with Azure services.

## Project Structure

```
askorb/
├── backend/             # Flask backend
│   ├── clients/         # Azure service clients
│   ├── models/          # Database models and data structures
│   ├── routes/          # API routes
│   ├── services/        # Azure service integrations
│   ├── venv/            # Python virtual environment
│   ├── config.py        # Configuration module
│   ├── example.env      # Example environment variables
│   ├── requirements.txt # Python dependencies
│   └── run.py           # Flask application entry point
└── frontend/            # React frontend
    ├── public/          # Static files
    ├── src/             # React components
    └── package.json     # Node.js dependencies
```

## Setup & Installation

### Backend (Flask)

1. Navigate to the backend directory:
   ```
   cd backend
   ```

2. Create a virtual environment (if not already created):
   ```
   python -m venv venv
   ```

3. Activate the virtual environment:
   - **Windows:**
     ```
     venv\Scripts\activate
     ```
   - **Mac/Linux:**
     ```
     source venv/bin/activate
     ```

4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

5. Create a `.env` file (copy from example.env) and update with your Azure credentials.

### Frontend (React)

1. Navigate to the frontend directory:
   ```
   cd frontend
   ```

2. Install dependencies:
   ```
   npm install
   ```

## Running the Application

### Start the Backend

1. Activate the virtual environment (if not already activated).
2. Navigate to the backend directory:
   ```
   cd backend
   ```
3. Run the Flask application:
   ```
   python run.py
   ```
   The backend will start on http://localhost:5001

### Start the Frontend

1. Navigate to the frontend directory:
   ```
   cd frontend
   ```
2. Start the Vite development server:
   ```
   npm run dev
   ```
   The frontend will start on http://localhost:5173

### Testing the Integration

Once both services are running, the React frontend should be able to communicate with the Flask backend. Visit http://localhost:5173 in your browser to see the integration in action.

## Azure Services Integration

The backend is designed to integrate with the following Azure services:

- **Azure SQL Database:** For storing user profiles, IT ticket history, and chat logs.
- **Azure Blob Storage:** For retrieving unstructured knowledge base documents.
- **Azure AI Search:** For RAG search indexing.
- **Azure OpenAI Service:** For LLM-based chatbot responses.

To use these services, update the `.env` file with your Azure credentials.

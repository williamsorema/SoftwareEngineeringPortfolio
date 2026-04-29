from config import  AZURE_SQL_CONNECTION_STRING as sql_string
import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, sessionmaker

"""
Module for Azure SQL Database integration.
Handles database operations for user profiles, IT ticket history, and chat logs.
"""
Base = declarative_base()

class AzureSQLClient:
    def __init__(self, connection_string=None):
        self.connection_string = connection_string or sql_string
        
    def connect(self):
        """
        Establishes connection to Azure SQL Database.
        In a real implementation, you would use pyodbc or another SQL driver.
        """
        if not self.connection_string:
            print("Warning: No connection string provided")
            return None
        
        # connection logic
        self.engine = sa.create_engine(self.connection_string)
        self.SessionLocal = sessionmaker(bind=self.engine)
        try:
            self.engine.connect()
            print("Successfully connected to Azure SQL.")
        except Exception as e:
            print("Connection failed:", e)

    
    def get_session(self):
        return self.SessionLocal()
    
    def disconnect(self):
        """
        Closes the database connection.
        """
        print("Disconnecting from Azure SQL Database...")
        return True 
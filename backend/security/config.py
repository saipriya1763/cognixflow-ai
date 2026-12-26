import os
from dotenv import load_dotenv

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "development")
API_BEARER_TOKEN = os.getenv("API_BEARER_TOKEN", "change-me-dev-token")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cognixflow.db")

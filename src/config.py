import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # --- DIRECTORIOS Y CREDENCIALES ---
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CREDENTIALS_FILE = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if CREDENTIALS_FILE:
        if not os.path.isabs(CREDENTIALS_FILE):
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.path.join(BASE_DIR, CREDENTIALS_FILE)

    # -----------------------------
    # GCP & VERTEX
    PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
    # Forzamos us-central1 si no está definido, ya que ahí viven los modelos nuevos
    LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

    # MODELO GEMINI (Aquí leemos tu variable)
    VERTEX_MODEL_NAME = os.getenv("VERTEX_MODEL_NAME", "gemini-2.0-flash-001")

    # RAG Settings
    RAG_BUCKET_NAME = os.getenv("RAG_BUCKET_NAME", "bbv_emisores")
    DATA_STORE_ID = os.getenv("DATA_STORE_ID")

    # Scraper API
    SCRAPER_BASE_URL = os.getenv("SCRAPER_API_BASE_URL")

    # Database
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME")
    DB_SCHEMA = os.getenv("DB_SCHEMA", "public")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")

    # Filtros RAG
    EXCLUDED_PREFIXES = ["EEFF_BG", "EEFF_ER", "BG_", "ER_"]


settings = Config()
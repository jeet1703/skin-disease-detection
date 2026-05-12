import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "DermaScan AI"
    PROJECT_VERSION: str = "1.0.0"
    
    # SECURITY
    SECRET_KEY: str = os.getenv("SECRET_KEY", "supersecretkeywhichshouldbechangedinprod")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # DATABASE
    DATABASE_URL: str = "sqlite:///./dermascan.db"

    # GEMINI
    # //gemini-api-key
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "AIzaSyDtKRmKVzt1b7kMTVhh4C8gfbfVJirogWk")

    # ML MODEL
    MODEL_PATH: str = "C:\pj\minor\project_folder_new\pytorch_outputs\best_model.pth"

settings = Settings()

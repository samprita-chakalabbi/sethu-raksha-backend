import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")


class Settings:
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'setu_raksha.db'}")
    JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me-in-env")
    JWT_ALGORITHM = "HS256"
    TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "480"))
    ACCOUNT_HASH_SALT = os.getenv("ACCOUNT_HASH_SALT", "setu-raksha-demo-salt")
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")]
    SEED = int(os.getenv("RANDOM_SEED", "42"))
    ARTIFACT_DIR = BASE_DIR / "app" / "ml" / "artifacts"


settings = Settings()

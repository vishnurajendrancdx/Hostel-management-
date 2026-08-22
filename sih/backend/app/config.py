import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

# Load the backend-local .env file before reading settings. Environment variables
# supplied by the operating system still take precedence.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

class Settings:
    PROJECT_NAME: str = "HostelIQ - Smart Hostel & Mess Management System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Security
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").lower()
    # Production must supply a durable, high-entropy secret through the environment.
    # A generated value is safe for local development but invalidates tokens on restart.
    SECRET_KEY: str = os.getenv("SECRET_KEY", secrets.token_urlsafe(48))
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 # 24 hours
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./hosteliq.db")
    
    # Outpass Rules
    PARENT_APPROVAL_TIMEOUT_HOURS: int = 12
    DEFAULT_RETURN_GRACE_MINUTES: int = 15

    # Demo and destructive operations must be opted into explicitly.
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "false").lower() == "true"
    ALLOW_RESEED: bool = os.getenv("ALLOW_RESEED", "false").lower() == "true"
    CORS_ORIGINS: list[str] = [
        origin.strip() for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",") if origin.strip()
    ]

    def validate_security(self) -> None:
        if self.ENVIRONMENT == "production" and not os.getenv("SECRET_KEY"):
            raise RuntimeError("SECRET_KEY must be configured in production")

settings = Settings()

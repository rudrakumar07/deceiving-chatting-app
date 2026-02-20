"""
This is where all the knobs and dials for the app live.
Pydantic reads these from environment variables or the .env file.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Where's the database? 
    # NOTE: Don't use these placeholders in production! Set real ones in your env.
    database_url: str = "postgresql+asyncpg://user:pass@localhost:5432/db"

    # Redis connection string
    redis_url: str = "redis://localhost:6379/0"

    # Secret key for the app. Keep this safe!
    secret_key: str = "change-this-to-a-random-secret-in-production"
    
    # Session and Login tweaks
    session_ttl_seconds: int = 3600  # Logout after an hour
    challenge_ttl_seconds: int = 30  # Challenges expire fast
    login_max_attempts: int = 5      # Max failed logins
    login_window_seconds: int = 300  # Window for retry

    # Rate limiting (hits per minute)
    rate_limit_per_minute: int = 90

    # How many people can we handle at once?
    max_concurrent_requests: int = 100

    # Friend request throttles
    friend_request_limit: int = 10
    friend_request_window_seconds: int = 3600 
    user_search_max_results: int = 20

    # Chat limits
    max_message_length: int = 2000
    message_history_page_size: int = 50

    # File upload controls (Admins can change these in the panel)
    max_upload_size_mb: int = 10
    allowed_extensions: list[str] = [".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf", ".txt", ".docx", ".zip"]

    # Security thresholds for the auto-lockdown system
    lockdown_trigger_threshold: int = 20  # Total strikes to trigger lockdown
    lockdown_duration_seconds: int = 1800 # How long to stay locked down (30 mins)

    # Bootstrapping the admin
    default_admin_username: str = "admin"
    default_admin_password: str = "change-me-immediately"

    # Backdoor keyword for the newspaper search
    hidden_keyword: str = "truth"

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }


# Share this instance everywhere
settings = Settings()

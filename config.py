from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:123456@localhost:5432/dispatch_db"
    API_PREFIX: str = "/api/v1"
    DEBUG: bool = True

    class Config:
        env_file = ".env"


settings = Settings()

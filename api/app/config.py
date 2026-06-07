from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    gemini_api_key: str
    zalo_gateway_url: str = "http://localhost:3001"
    gateway_secret: str = "changeme"

    class Config:
        env_file = ".env"


settings = Settings()

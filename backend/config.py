from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "theywork4you"
    RADA_API_BASE: str = "https://data.rada.gov.ua"
    IPORTAL_API_BASE: str = "https://iportal.rada.gov.ua/api"
    PROZORRO_API_BASE: str = "https://prozorro.gov.ua/api/2.5"
    NAZK_API_BASE: str = "https://public-api.nazk.gov.ua/v2"
    RATE_LIMIT_DELAY: float = 1.5
    GEMINI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

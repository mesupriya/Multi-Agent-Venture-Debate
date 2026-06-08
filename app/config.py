import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    
    # Defaults for LLM configuration
    model_name: str = os.getenv("MODEL_NAME", "gpt-4o-mini")
    temperature: float = 0.5

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    API_TITLE: str = "Digital Forensics AI Assistant"
    API_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    
    AZURE_OPENAI_ENDPOINT: str = "https://your-forensics-ai.openai.azure.com/"
    AZURE_OPENAI_KEY: str = "your-forensics-api-key"
    AZURE_OPENAI_VERSION: str = "2024-02-01"
    AZURE_OPENAI_DEPLOYMENT_NAME: str = "gpt-4o-forensics"
    
    AZURE_INFERENCE_ENDPOINT: str = "https://your-forensics-inference.openai.azure.com/"
    AZURE_INFERENCE_KEY: str = "your-forensics-inference-key"
    
    AZURE_BLOB_CONNECTION_STRING: str = "DefaultEndpointsProtocol=https;AccountName=forensicsstorage;AccountKey=your-key;EndpointSuffix=core.windows.net"
    AZURE_BLOB_CONTAINER_NAME: str = "forensics-documents"
    
    API_KEY_HEADER: str = "X-API-Key"
    ALLOWED_API_KEYS: list[str] = ["forensics-api-key-2024"]
    JWT_SECRET_KEY: str = "forensics-jwt-secret-key-2024"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 3600
    
    DEFAULT_MAX_TOKENS: int = 2000
    DEFAULT_TEMPERATURE: float = 0.3
    SUPPORTED_MODELS: list[str] = ["llama", "gpt-4o"]
    
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
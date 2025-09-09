from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from pydantic import BaseModel
from enum import Enum
import uuid
from datetime import datetime

class ModelType(str, Enum):
    GPT4 = "gpt-4o"
    CUSTOM_LLAMA = "llama"

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    model: ModelType
    messages: List[ChatMessage]
    max_tokens: Optional[int] = 2000
    temperature: Optional[float] = 0.3
    top_p: Optional[float] = 1.0
    frequency_penalty: Optional[float] = 0.0
    presence_penalty: Optional[float] = 0.0
    stop: Optional[List[str]] = None
    stream: Optional[bool] = False

class ChatResponse(BaseModel):
    id: str
    model: str
    content: str
    role: str = "assistant"
    finish_reason: str
    usage: Optional[Dict[str, int]] = None
    created_at: str

class ModelClient(ABC):
    def __init__(self, model_type: ModelType):
        self.model_type = model_type
    
    @abstractmethod
    def chat_completion(self, request: ChatRequest) -> ChatResponse:
        pass
    
    @abstractmethod
    def validate_connection(self) -> bool:
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        pass

class ModelRegistry:
    def __init__(self):
        self._clients: Dict[ModelType, ModelClient] = {}
    
    def register_client(self, model_type: ModelType, client: ModelClient):
        self._clients[model_type] = client
    
    def get_client(self, model_type: ModelType) -> Optional[ModelClient]:
        return self._clients.get(model_type)
    
    def list_available_models(self) -> List[str]:
        return [model_type.value for model_type in self._clients.keys()]
    
    def health_check(self) -> Dict[str, bool]:
        results = {}
        for model_type, client in self._clients.items():
            try:
                results[model_type.value] = client.validate_connection()
            except Exception:
                results[model_type.value] = False
        return results

model_registry = ModelRegistry()
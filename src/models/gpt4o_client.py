import httpx
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
import json
from pathlib import Path

from .base import ModelClient, ModelType, ChatRequest, ChatResponse, ChatMessage
from ..config.settings import settings

logger = logging.getLogger(__name__)

class ChatHistory:
    def __init__(self, max_history: int = 10):
        self.messages: List[ChatMessage] = []
        self.max_history = max_history
    
    def add_message(self, message: ChatMessage):
        self.messages.append(message)
        if len(self.messages) > self.max_history:
            self.messages = self.messages[-self.max_history:]
    
    def clear(self):
        self.messages = []
    
    def save(self, path: str):
        with open(path, 'w') as f:
            json.dump([msg.model_dump() for msg in self.messages], f)
    
    def load(self, path: str):
        if Path(path).exists():
            with open(path, 'r') as f:
                data = json.load(f)
                self.messages = [ChatMessage(**msg) for msg in data]

class GPT4OClient(ModelClient):
    def __init__(self, model_type: ModelType = ModelType.GPT4, max_history: int = 10, conversation_path: Optional[str] = None):
        super().__init__(model_type)
       
        self.endpoint = settings.AZURE_OPENAI_ENDPOINT.rstrip('/')
        self.api_key = settings.AZURE_OPENAI_KEY
        self.api_version = settings.AZURE_OPENAI_VERSION
        self.deployment_name = settings.AZURE_OPENAI_DEPLOYMENT_NAME
        
        self.client = httpx.Client(
            timeout=httpx.Timeout(60.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=100)
        )
        self.conversation_path = conversation_path
        self.chat_history = ChatHistory(max_history=max_history)
        if conversation_path and Path(conversation_path).exists():
            self.chat_history.load(conversation_path)

    def _get_headers(self) -> Dict[str, str]:
        return {
            "api-key": self.api_key,
            "Content-Type": "application/json",
            "User-Agent": f"{settings.API_TITLE}/{settings.API_VERSION}"
        }

    def _build_url(self) -> str:
        return f"{self.endpoint}/openai/deployments/{self.deployment_name}/chat/completions?api-version={self.api_version}"

    def chat_completion(self, request: ChatRequest) -> ChatResponse:
        for message in request.messages:
            self.chat_history.add_message(message)
        
        context_messages = [msg.model_dump() for msg in self.chat_history.messages]
        
        system_message = {
            "role": "system",
            "content": """You are a specialized digital forensics AI assistant with expertise in:

- Computer and mobile device forensics
- Network forensics and intrusion analysis
- Malware analysis and reverse engineering
- Data recovery and file system forensics
- Legal procedures and evidence handling
- Forensic tool usage and methodologies
- Chain of custody and documentation

Provide accurate, detailed, and professional responses. Always emphasize the importance of proper legal procedures and consulting with legal professionals when appropriate."""
        }
        
        context_messages.insert(0, system_message)
        
        try:
            payload = {
                "model": self.deployment_name,
                "messages": context_messages,
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
                "top_p": request.top_p,
                "frequency_penalty": request.frequency_penalty,
                "presence_penalty": request.presence_penalty,
            }
            if request.stop:
                payload["stop"] = request.stop
                
            logger.info(f"Sending request to GPT-4o: {len(context_messages)} messages")
            response = self.client.post(
                self._build_url(),
                headers=self._get_headers(),
                json=payload
            )
            
            if response.status_code != 200:
                error_detail = f"HTTP {response.status_code}: {response.text}"
                logger.error(f"GPT-4o API error: {error_detail}")
                raise Exception(f"GPT-4o API error: {error_detail}")
                
            result = response.json()
            choice = result["choices"][0]
            message = choice["message"]
            usage = result.get("usage")
            if usage:
                usage = {k: v for k, v in usage.items() if isinstance(v, int)}
                
            chat_response = ChatResponse(
                id=result.get("id", str(uuid.uuid4())),
                model=self.model_type.value,
                content=message["content"],
                role=message["role"],
                finish_reason=choice.get("finish_reason", "stop"),
                usage=usage,
                created_at=datetime.utcnow().isoformat()
            )
            
            self.chat_history.add_message(ChatMessage(role="assistant", content=message["content"]))
            if self.conversation_path:
                self.chat_history.save(self.conversation_path)
                
            logger.info(f"GPT-4o response generated successfully. Tokens used: {result.get('usage', {}).get('total_tokens', 'unknown')}")
            return chat_response
            
        except httpx.TimeoutException:
            logger.error("GPT-4o API request timed out")
            raise Exception("Request to GPT-4o timed out")
        except httpx.RequestError as e:
            logger.error(f"GPT-4o API request failed: {str(e)}")
            raise Exception(f"Failed to connect to GPT-4o: {str(e)}")
        except KeyError as e:
            logger.error(f"Unexpected GPT-4o API response format: {str(e)}")
            raise Exception(f"Invalid response from GPT-4o: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in GPT-4o client: {str(e)}")
            raise

    def validate_connection(self) -> bool:
        try:
            test_payload = {
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 1
            }
            response = self.client.post(
                self._build_url(),
                headers=self._get_headers(),
                json=test_payload
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to validate GPT-4o connection: {str(e)}")
            return False

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "model_type": self.model_type.value,
            "provider": "Azure OpenAI",
            "deployment_name": self.deployment_name,
            "api_version": self.api_version,
            "specialization": "Digital Forensics",
            "capabilities": {
                "chat_completion": True,
                "context_management": True,
                "conversation_persistence": bool(self.conversation_path),
                "streaming": False,
                "function_calling": True,
                "vision": False,
                "forensics_analysis": True
            },
            "limits": {
                "max_tokens": 128000,
                "context_window": 128000
            },
            "max_history": self.chat_history.max_history
        }

    def clear_conversation(self):
        self.chat_history.clear()
        if self.conversation_path and Path(self.conversation_path).exists():
            Path(self.conversation_path).unlink()

    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.client.close()
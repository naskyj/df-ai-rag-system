from typing import Dict, Any, List, Optional
import uuid
from datetime import datetime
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
    
    def get_context(self, max_tokens: int = 2000) -> str:
        context = []
        total_tokens = 0
        
        for msg in reversed(self.messages):
            msg_tokens = len(msg.content) // 4
            if total_tokens + msg_tokens > max_tokens:
                break
                
            context.insert(0, f"{msg.role}: {msg.content}")
            total_tokens += msg_tokens
            
        return "\n".join(context)
    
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

class LlamaClient(ModelClient):
    def __init__(
        self, 
        model_type: ModelType = ModelType.CUSTOM_LLAMA,
        model_name: str = "Llama-3.3-70B-Instruct",  
        max_history: int = 10,
        conversation_path: Optional[str] = None,
        max_tokens: int = 4096
    ):
        super().__init__(model_type)
        self.model_name = model_name
        self.conversation_path = conversation_path
        self.chat_history = ChatHistory(max_history=max_history)
        self.model = None
        
        if conversation_path and Path(conversation_path).exists():
            self.chat_history.load(conversation_path)
    
    def chat_completion(self, request: ChatRequest) -> ChatResponse:
        if self.model is None:
            raise Exception("Azure Inference Client not initialized. Please call load_from_azure first.")
        
        from azure.ai.inference.models import SystemMessage, UserMessage, AssistantMessage
        
        for message in request.messages:
            self.chat_history.add_message(message)
        
        system_prompt = """You are a specialized digital forensics AI assistant. You help investigators analyze digital evidence, understand forensic procedures, and provide technical guidance on digital forensics investigations. You have expertise in:

- Computer forensics and mobile device forensics
- Network forensics and log analysis
- Malware analysis and reverse engineering
- Data recovery and file system analysis
- Legal procedures and chain of custody
- Forensic tool usage and best practices
- Evidence preservation and documentation

Always provide accurate, detailed, and professional responses. When discussing legal matters, remind users to consult with legal professionals."""
        
        azure_messages = [SystemMessage(content=system_prompt)]
        
        for msg in self.chat_history.messages:
            if msg.role == "user":
                azure_messages.append(UserMessage(content=msg.content))
            elif msg.role == "assistant":
                azure_messages.append(AssistantMessage(content=msg.content))
        
        try:
            response = self.model.complete(
                model=self.model_name,
                messages=azure_messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                presence_penalty=request.presence_penalty,
                frequency_penalty=request.frequency_penalty
            )
            
            response_text = response.choices[0].message.content
            
            usage_data = {}
            if hasattr(response, 'usage') and response.usage:
                for key, value in response.usage.__dict__.items():
                    if isinstance(value, int):
                        usage_data[key] = value
                
                if not usage_data:
                    total_chars = sum(len(m.content) for m in azure_messages)
                    usage_data = {
                        "prompt_tokens": total_chars // 4,
                        "completion_tokens": len(response_text) // 4,
                        "total_tokens": (total_chars + len(response_text)) // 4
                    }
            
            response = ChatResponse(
                id=str(uuid.uuid4()),
                model=self.model_type.value,
                content=response_text,
                role="assistant",
                finish_reason=response.choices[0].finish_reason,
                usage=usage_data,
                created_at=datetime.utcnow().isoformat()
            )
            
            self.chat_history.add_message(ChatMessage(
                role="assistant",
                content=response_text
            ))
            
            if self.conversation_path:
                self.chat_history.save(self.conversation_path)
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating Llama response: {str(e)}")
            raise

    def validate_connection(self) -> bool:
        return self.model is not None

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "model_type": self.model_type.value,
            "model_name": self.model_name,
            "provider": "Azure AI Foundry",
            "specialization": "Digital Forensics",
            "capabilities": {
                "chat_completion": True,
                "context_management": True,
                "conversation_persistence": bool(self.conversation_path),
                "forensics_analysis": True
            },
            "context_window": 4096,
            "max_history": self.chat_history.max_history
        }
    
    def clear_conversation(self):
        self.chat_history.clear()
        if self.conversation_path and Path(self.conversation_path).exists():
            Path(self.conversation_path).unlink()

    def load_from_azure(self):
        try:
            from azure.ai.inference import ChatCompletionsClient
            from azure.core.credentials import AzureKeyCredential
            
            self.model = ChatCompletionsClient(
                endpoint=settings.AZURE_INFERENCE_ENDPOINT,
                credential=AzureKeyCredential(settings.AZURE_INFERENCE_KEY),
                api_version="2024-05-01-preview"
            )
            
            try:
                test_messages = [{"role": "user", "content": "test"}]
                self.model.complete(
                    messages=test_messages,
                    model=self.model_name,
                    max_tokens=1
                )
            except Exception as e:
                if "unknown_model" in str(e).lower():
                    available_models = "Check your Azure AI service deployment for available models"
                    raise Exception(
                        f"Model '{self.model_name}' not found in Azure AI service. {available_models}"
                    )
                raise
            
            logger.info(f"Successfully initialized Azure Inference Client for {self.model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Azure Inference Client: {str(e)}")
            raise
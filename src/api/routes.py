from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any
import logging
from datetime import datetime

from ..models.base import ChatRequest, ChatResponse, ModelType, model_registry
from ..utils.auth import authenticate_user
from ..config.settings import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix=settings.API_PREFIX)

@router.post("/chat/completions", response_model=ChatResponse)
def chat_completions(
    request: ChatRequest,
    user: Dict[str, Any] = Depends(authenticate_user),
    background_tasks: BackgroundTasks = None
):
    try:
        logger.info(f"Chat completion request for model: {request.model.value}")
        
        client = model_registry.get_client(request.model)
        if not client:
            raise HTTPException(
                status_code=400,
                detail=f"Model '{request.model.value}' is not available. "
                       f"Available models: {model_registry.list_available_models()}"
            )
        
        if not request.messages:
            raise HTTPException(status_code=400, detail="Messages cannot be empty")
        
        if len(request.messages) > 50:
            raise HTTPException(status_code=400, detail="Too many messages in conversation")
        
        response = client.chat_completion(request)
        
        if background_tasks:
            background_tasks.add_task(
                log_usage,
                user_id=user.get('sub'),
                model=request.model.value,
                tokens_used=response.usage.get('total_tokens', 0) if response.usage else 0
            )
        
        logger.info(f"Chat completion successful for model: {request.model.value}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat completion failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/models")
def list_models(user: Dict[str, Any] = Depends(authenticate_user)):
    try:
        available_models = []
        
        for model_type in model_registry._clients.keys():
            client = model_registry.get_client(model_type)
            model_info = client.get_model_info()
            available_models.append(model_info)
        
        return {
            "data": available_models,
            "total": len(available_models)
        }
        
    except Exception as e:
        logger.error(f"Failed to list models: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve model information")

@router.get("/models/{model_name}")
def get_model_info(
    model_name: str,
    user: Dict[str, Any] = Depends(authenticate_user)
):
    try:
        model_type = None
        for mt in ModelType:
            if mt.value == model_name:
                model_type = mt
                break
        
        if not model_type:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        
        client = model_registry.get_client(model_type)
        if not client:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not available")
        
        return client.get_model_info()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get model info for {model_name}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve model information")

@router.get("/health")
def health_check():
    try:
        model_health = model_registry.health_check()
        all_healthy = all(model_health.values())
        status_code = 200 if all_healthy else 503
        
        return {
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.utcnow().isoformat(),
            "models": model_health,
            "version": settings.API_VERSION
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),
            "version": settings.API_VERSION
        }

@router.post("/auth/token")
def create_token():
    if not settings.JWT_SECRET_KEY:
        raise HTTPException(status_code=501, detail="JWT authentication not configured")
    try:
        from ..utils.auth import create_access_token
        token = create_access_token(data={"sub": "forensics-user"})
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
    except Exception as e:
        logger.error(f"Token creation failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create token")

def log_usage(user_id: str, model: str, tokens_used: int):
    try:
        logger.info(f"Usage: user={user_id}, model={model}, tokens={tokens_used}, timestamp={datetime.utcnow().isoformat()}")
    except Exception as e:
        logger.error(f"Failed to log usage: {str(e)}")
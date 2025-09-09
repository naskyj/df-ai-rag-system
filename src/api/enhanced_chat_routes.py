from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

from ..models.base import ChatRequest, ChatResponse, ModelType, model_registry
from ..models.gpt4o_client import GPT4OClient
from ..models.llama_client import LlamaClient
from ..utils.auth import authenticate_user
from ..config.settings import settings
from ..utils.enhanced_rag_system import EnhancedRAGSystem

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/forensics-chat")

enhanced_rag_system = None

def get_enhanced_rag_system():
    global enhanced_rag_system
    if enhanced_rag_system is None and settings.AZURE_BLOB_CONNECTION_STRING:
        enhanced_rag_system = EnhancedRAGSystem(
            connection_string=settings.AZURE_BLOB_CONNECTION_STRING,
            container_name=settings.AZURE_BLOB_CONTAINER_NAME
        )
    return enhanced_rag_system

@router.post("/analyze-evidence")
def analyze_evidence(
    request: ChatRequest,
    user: Dict[str, Any] = Depends(authenticate_user),
    background_tasks: BackgroundTasks = None
):
    """
    Specialized endpoint for digital forensics evidence analysis using AI models.
    """
    try:
        logger.info(f"Evidence analysis request for model: {request.model.value}")
        
        client = model_registry.get_client(request.model)
        if not client:
            raise HTTPException(status_code=404, detail=f"Model {request.model.value} not available")
        
        if not request.messages:
            raise HTTPException(status_code=400, detail="Messages cannot be empty")
        
        if len(request.messages) > 50:
            raise HTTPException(status_code=400, detail="Too many messages in conversation")
        
        response = client.chat_completion(request)
        
        if background_tasks:
            background_tasks.add_task(
                log_forensics_usage,
                user_id=user.get('sub'),
                model=request.model.value,
                tokens_used=response.usage.get('total_tokens', 0) if response.usage else 0,
                analysis_type="evidence_analysis"
            )
        
        logger.info(f"Evidence analysis completed for model: {request.model.value}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Evidence analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/malware-analysis")
def malware_analysis(
    request: ChatRequest,
    user: Dict[str, Any] = Depends(authenticate_user),
    background_tasks: BackgroundTasks = None
):
    """
    Specialized endpoint for malware analysis and threat assessment.
    """
    try:
        logger.info(f"Malware analysis request for model: {request.model.value}")
        
        client = model_registry.get_client(request.model)
        if not client:
            raise HTTPException(status_code=404, detail=f"Model {request.model.value} not available")
        
        if not request.messages:
            raise HTTPException(status_code=400, detail="Messages cannot be empty")
        
        response = client.chat_completion(request)
        
        if background_tasks:
            background_tasks.add_task(
                log_forensics_usage,
                user_id=user.get('sub'),
                model=request.model.value,
                tokens_used=response.usage.get('total_tokens', 0) if response.usage else 0,
                analysis_type="malware_analysis"
            )
        
        logger.info(f"Malware analysis completed for model: {request.model.value}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Malware analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/network-forensics")
def network_forensics(
    request: ChatRequest,
    user: Dict[str, Any] = Depends(authenticate_user),
    background_tasks: BackgroundTasks = None
):
    """
    Specialized endpoint for network forensics analysis.
    """
    try:
        logger.info(f"Network forensics request for model: {request.model.value}")
        
        client = model_registry.get_client(request.model)
        if not client:
            raise HTTPException(status_code=404, detail=f"Model {request.model.value} not available")
        
        if not request.messages:
            raise HTTPException(status_code=400, detail="Messages cannot be empty")
        
        response = client.chat_completion(request)
        
        if background_tasks:
            background_tasks.add_task(
                log_forensics_usage,
                user_id=user.get('sub'),
                model=request.model.value,
                tokens_used=response.usage.get('total_tokens', 0) if response.usage else 0,
                analysis_type="network_forensics"
            )
        
        logger.info(f"Network forensics analysis completed for model: {request.model.value}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Network forensics analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/case-documents/upload")
def upload_case_document(
    title: str,
    content: str,
    doc_type: str = "evidence",
    metadata: Dict[str, Any] = None,
    user: Dict[str, Any] = Depends(authenticate_user)
):
    """Upload a forensics case document to Azure Blob Storage for RAG"""
    try:
        rag = get_enhanced_rag_system()
        if not rag:
            raise HTTPException(status_code=500, detail="Azure Blob Storage not configured")
        
        doc_id = rag.upload_document(title, content, doc_type, metadata)
        
        return {
            "status": "success",
            "message": f"Case document '{title}' uploaded successfully",
            "document_id": doc_id,
            "type": doc_type
        }
        
    except Exception as e:
        logger.error(f"Failed to upload case document: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")

@router.get("/case-documents/search")
def search_case_documents(
    query: str,
    limit: int = 5,
    user: Dict[str, Any] = Depends(authenticate_user)
):
    """Search forensics case documents using enhanced RAG system"""
    try:
        rag = get_enhanced_rag_system()
        if not rag:
            raise HTTPException(status_code=500, detail="Azure Blob Storage not configured")
        
        results = rag.search_documents_enhanced(query, limit)
        
        return {
            "status": "success",
            "query": query,
            "results": results,
            "total_results": len(results)
        }
        
    except Exception as e:
        logger.error(f"Failed to search case documents: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to search documents: {str(e)}")

@router.get("/context/generate")
def generate_context_for_question(
    question: str,
    max_context_length: int = 3000,
    user: Dict[str, Any] = Depends(authenticate_user)
):
    """Generate enhanced context for a specific forensics question"""
    try:
        rag = get_enhanced_rag_system()
        if not rag:
            raise HTTPException(status_code=500, detail="Azure Blob Storage not configured")
        
        context = rag.generate_enhanced_context(question, max_context_length)
        
        return {
            "status": "success",
            "question": question,
            "context": context,
            "context_length": len(context)
        }
        
    except Exception as e:
        logger.error(f"Failed to generate context: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate context: {str(e)}")

@router.post("/conversation/clear")
def clear_conversation(
    user: Dict[str, Any] = Depends(authenticate_user)
):
    """Clear the conversation history for the current user"""
    try:
        for model_type in [ModelType.GPT4, ModelType.CUSTOM_LLAMA]:
            client = model_registry.get_client(model_type)
            if client and hasattr(client, 'clear_conversation'):
                client.clear_conversation()
        
        return {"status": "success", "message": "Conversation cleared"}
        
    except Exception as e:
        logger.error(f"Failed to clear conversation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
def get_forensics_chat_status(
    user: Dict[str, Any] = Depends(authenticate_user)
):
    """Get digital forensics AI system status and capabilities"""
    try:
        models_info = {}
        rag = get_enhanced_rag_system()
        
        for model_type in [ModelType.GPT4, ModelType.CUSTOM_LLAMA]:
            client = model_registry.get_client(model_type)
            if client:
                try:
                    model_info = client.get_model_info()
                    models_info[model_type.value] = model_info
                except Exception as e:
                    models_info[model_type.value] = {"error": str(e)}
        
        return {
            "status": "ready" if models_info else "not_available",
            "models": models_info,
            "rag_available": bool(rag),
            "specialization": "Digital Forensics",
            "capabilities": [
                "evidence_analysis",
                "malware_analysis", 
                "network_forensics",
                "case_document_management",
                "forensic_procedures"
            ]
        }
        
    except Exception as e:
        logger.error(f"Failed to get forensics chat status: {str(e)}")
        return {
            "status": "error",
            "message": f"Status check failed: {str(e)}",
            "rag_available": False
        }

def log_forensics_usage(
    user_id: str, 
    model: str, 
    tokens_used: int, 
    analysis_type: str = "general"
):
    """Log forensics AI usage for monitoring"""
    try:
        logger.info(
            f"Forensics Usage: user={user_id}, model={model}, tokens={tokens_used}, "
            f"analysis_type={analysis_type}"
        )
    except Exception as e:
        logger.error(f"Failed to log forensics usage: {str(e)}")
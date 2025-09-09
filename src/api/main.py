from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Dict, Any

from ..config.settings import settings
from ..utils.retry import retry
from .routes import router
from .enhanced_chat_routes import router as enhanced_chat_router

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)

model_init_status: Dict[str, Any] = {
    "is_initialized": False,
    "last_error": None,
    "models": {}
}

@retry(retries=3, delay=2.0, backoff=2.0)
def initialize_model(model_type: str, client: Any) -> bool:
    logger.info(f"Initializing {model_type} model...")
    
    try:
        if hasattr(client, 'load_from_azure'):
            client.load_from_azure()
        
        is_healthy = client.validate_connection()
        if not is_healthy:
            raise Exception(f"{model_type} connection validation failed")
        
        model_init_status["models"][model_type] = {
            "status": "ready",
            "last_error": None,
            "last_success": datetime.utcnow().isoformat()
        }
        return True
        
    except Exception as e:
        model_init_status["models"][model_type] = {
            "status": "failed",
            "last_error": str(e),
            "last_attempt": datetime.utcnow().isoformat()
        }
        raise

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.API_TITLE} v{settings.API_VERSION}")
    logger.info("Initializing digital forensics AI models...")
    
    try:
        from ..models.base import model_registry, ModelType
        from ..models.llama_client import LlamaClient
        from ..models.gpt4o_client import GPT4OClient
        
        startup_time = datetime.utcnow()
        model_init_status["startup_time"] = startup_time.isoformat()
        model_init_status["initialized_models"] = []
        
        try:
            logger.info("Initializing Llama model for digital forensics...")
            llama_client = LlamaClient(
                model_type=ModelType.CUSTOM_LLAMA,
                model_name="Llama-3.3-70B-Instruct",
                max_history=10,
                conversation_path="llama_forensics_chat.json"
            )
            initialize_model("llama", llama_client)
            model_registry.register_client(ModelType.CUSTOM_LLAMA, llama_client)
            model_init_status["initialized_models"].append("llama")
            logger.info("✓ Llama model initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Llama model: {str(e)}")
            model_init_status["models"]["llama"] = {
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        
        try:
            logger.info("Initializing GPT-4o model for digital forensics...")
            gpt4o_client = GPT4OClient(
                model_type=ModelType.GPT4,
                max_history=10,
                conversation_path="gpt4o_forensics_chat.json"
            )
            initialize_model("gpt-4o", gpt4o_client)
            model_registry.register_client(ModelType.GPT4, gpt4o_client)
            model_init_status["initialized_models"].append("gpt-4o")
            logger.info("✓ GPT-4o model initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize GPT-4o model: {str(e)}")
            model_init_status["models"]["gpt-4o"] = {
                "status": "failed",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        
        logger.info("Performing final health check...")
        health_results = model_registry.health_check()
        
        has_working_models = any(health_results.values())
        model_init_status["is_initialized"] = has_working_models
        model_init_status["initialization_time"] = (datetime.utcnow() - startup_time).total_seconds()
        
        if has_working_models:
            logger.info(f"Digital forensics AI started with models: {', '.join(model_init_status['initialized_models'])}")
            for model, is_healthy in health_results.items():
                status = "✓" if is_healthy else "⚠"
                logger.info(f"{status} {model}: {'healthy' if is_healthy else 'unhealthy'}")
        else:
            logger.warning("Application started but no models were successfully initialized")

    except Exception as e:
        error_msg = f"Startup initialization failed: {str(e)}"
        logger.error(error_msg)
        model_init_status["is_initialized"] = False
        model_init_status["last_error"] = error_msg
    
    yield
    
    logger.info("Initiating graceful shutdown...")
    
    try:
        for model_type, client in model_registry._clients.items():
            try:
                if hasattr(client, 'client') and hasattr(client.client, 'close'):
                    client.client.close()
                    logger.info(f"✓ Closed {model_type} client successfully")
            except Exception as e:
                logger.error(f"Failed to close {model_type} client: {str(e)}")
        
        logger.info("✓ All clients closed successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {str(e)}")

app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description="""
    Digital Forensics AI Assistant - A specialized AI system for digital forensics analysis and investigation support.
    
    ## Features
    - Llama 3.3 70B for advanced reasoning and analysis
    - GPT-4o for comprehensive forensics knowledge
    - RAG system for case document analysis
    - Specialized forensics terminology and procedures
    - Evidence analysis and reporting capabilities
    
    ## Authentication
    - **API Key**: Include `X-API-Key` header with your API key
    - **Bearer Token**: Include `Authorization: Bearer <token>` header
    
    ## Rate Limits
    - Default: 100 requests per hour per API key/user
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else [
        "https://digital-forensics-ai.azurewebsites.net"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*", "digital-forensics-ai.azurewebsites.net"]
    )

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    request_id = str(uuid.uuid4())
    
    request.state.request_id = request_id
    
    logger.info(f"Request {request_id}: {request.method} {request.url}")
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        logger.info(
            f"Request {request_id} completed: "
            f"status={response.status_code} "
            f"time={process_time:.3f}s"
        )
        
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(
            f"Request {request_id} failed: "
            f"error={str(e)} "
            f"time={process_time:.3f}s"
        )
        raise

@app.exception_handler(500)
async def internal_server_error_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, 'request_id', 'unknown')
    logger.error(f"Internal server error in request {request_id}: {str(exc)}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "request_id": request_id,
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred"
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    request_id = getattr(request.state, 'request_id', 'unknown')
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "request_id": request_id
        }
    )

app.include_router(router)
app.include_router(enhanced_chat_router)

@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.API_TITLE}",
        "version": settings.API_VERSION,
        "docs": "/docs",
        "health": "/api/v1/health"
    }

@app.get("/api/v1/status")
def api_status():
    return {
        "api_title": settings.API_TITLE,
        "version": settings.API_VERSION,
        "debug": settings.DEBUG,
        "supported_models": settings.SUPPORTED_MODELS,
        "authentication_methods": ["api_key", "jwt"] if settings.JWT_SECRET_KEY else ["api_key"],
        "rate_limits": {
            "requests_per_hour": settings.RATE_LIMIT_REQUESTS,
            "period_seconds": settings.RATE_LIMIT_PERIOD
        }
    }

@app.get("/api/v1/warmup")
def warmup():
    try:
        from ..models.base import model_registry
        
        health_results = model_registry.health_check()
        current_time = datetime.utcnow()
        
        for model, is_healthy in health_results.items():
            if model not in model_init_status["models"]:
                model_init_status["models"][model] = {}
            
            model_init_status["models"][model].update({
                "current_status": "healthy" if is_healthy else "unhealthy",
                "last_checked": current_time.isoformat()
            })
        
        return {
            "status": "ready" if all(health_results.values()) else "degraded",
            "initialization_details": model_init_status,
            "current_health": health_results,
            "timestamp": current_time.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Warmup check failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.api.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
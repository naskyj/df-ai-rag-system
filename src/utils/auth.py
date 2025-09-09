from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.security.api_key import APIKeyHeader
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging

from ..config.settings import settings

logger = logging.getLogger(__name__)

# Security schemes
api_key_header = APIKeyHeader(name=settings.API_KEY_HEADER, auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)

class AuthenticationError(Exception):
    """Custom authentication error"""
    pass

class RateLimitError(Exception):
    """Rate limit exceeded error"""
    pass

# Simple in-memory rate limiting (use Redis in production)
rate_limit_store: Dict[str, Dict[str, Any]] = {}

def create_access_token(data: Dict[str, Any]) -> str:
    """Create JWT access token"""
    if not settings.JWT_SECRET_KEY:
        raise ValueError("JWT_SECRET_KEY not configured")
    
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def verify_token(token: str) -> Dict[str, Any]:
    """Verify JWT token"""
    if not settings.JWT_SECRET_KEY:
        raise AuthenticationError("JWT not configured")
    
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired")
    except jwt.JWTError:
        raise AuthenticationError("Invalid token")

def verify_api_key(api_key: str) -> bool:
    """Verify API key"""
    # If no API keys configured, allow all (development). In prod, configure keys.
    if not settings.ALLOWED_API_KEYS:
        logger.warning("No API keys configured - allowing all requests")
        return True
    
    return api_key in set(settings.ALLOWED_API_KEYS)

def check_rate_limit(client_id: str) -> bool:
    """Check if client has exceeded rate limit"""
    now = datetime.utcnow()
    
    if client_id not in rate_limit_store:
        rate_limit_store[client_id] = {
            "requests": 1,
            "window_start": now
        }
        return True
    
    client_data = rate_limit_store[client_id]
    time_diff = (now - client_data["window_start"]).total_seconds()
    
    # Reset window if period has passed
    if time_diff >= settings.RATE_LIMIT_PERIOD:
        rate_limit_store[client_id] = {
            "requests": 1,
            "window_start": now
        }
        return True
    
    # Check if limit exceeded
    if client_data["requests"] >= settings.RATE_LIMIT_REQUESTS:
        return False
    
    # Increment request count
    client_data["requests"] += 1
    return True

async def get_current_user_api_key(api_key: Optional[str] = Security(api_key_header)) -> str:
    """Validate API key authentication"""
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required",
            headers={"WWW-Authenticate": "ApiKey"}
        )
    
    if not verify_api_key(api_key):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"}
        )
    
    # Rate limiting
    if not check_rate_limit(api_key):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Max {settings.RATE_LIMIT_REQUESTS} requests per {settings.RATE_LIMIT_PERIOD} seconds"
        )
    
    return api_key

async def get_current_user_jwt(credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme)) -> Dict[str, Any]:
    """Validate JWT token authentication"""
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    try:
        payload = verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        
        # Rate limiting
        if not check_rate_limit(user_id):
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Max {settings.RATE_LIMIT_REQUESTS} requests per {settings.RATE_LIMIT_PERIOD} seconds"
            )
        
        return payload
        
    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))

# Flexible authentication dependency
async def authenticate_user(
    api_key: Optional[str] = Security(api_key_header),
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme)
) -> Dict[str, Any]:
    """Authenticate user using either API key or JWT token"""
    
    # Try JWT first
    if credentials:
        return await get_current_user_jwt(credentials)
    
    # Fall back to API key
    if api_key:
        api_key_result = await get_current_user_api_key(api_key)
        return {"sub": api_key_result, "auth_type": "api_key"}
    
    # No authentication provided
    raise HTTPException(
        status_code=401,
        detail="Authentication required. Provide either API key or Bearer token",
        headers={"WWW-Authenticate": "ApiKey, Bearer"}
    )
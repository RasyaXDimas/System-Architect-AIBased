"""
FastAPI backend for AI System Architect Agent.
REST API untuk programmatic access dengan rate limiting dan authentication.
"""

from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager
import time
import uvicorn
import os
from typing import Optional

from ..core.agent import SystemArchitectAgent
from ..models.schemas import (
    ArchitectureRequest, 
    ArchitectureOutput, 
    HealthCheck,
    SessionState
)
from ..utils.config import get_settings, validate_critical_settings, get_allowed_origins
from ..utils.logger import setup_logging, get_logger
from ..exceptions import ArchitectException, APIError, APIKeyError, RateLimitError, AuthenticationError

# Setup logging
setup_logging()
logger = get_logger("api")

# Rate limiter setup
limiter = Limiter(key_func=get_remote_address)

# Security setup
security = HTTPBearer(auto_error=False)

agent_instance: Optional[SystemArchitectAgent] = None


def verify_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> str:
    """Verify bearer token from Authorization header."""
    settings = get_settings()
    
    # Get expected token from environment (for simple API key auth)
    expected_token = os.getenv("API_BEARER_TOKEN", "")
    
    # If no token configured, skip auth (development mode)
    if not expected_token:
        return "dev"
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if credentials.credentials != expected_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return credentials.credentials


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    global agent_instance
    
    logger.info("Starting AI System Architect API...")
    errors = validate_critical_settings()
    if errors:
        logger.error(f"Configuration errors: {errors}")
        raise RuntimeError(f"Invalid configuration: {errors}")
    
    agent_instance = SystemArchitectAgent()
    logger.info("Agent initialized successfully")
    
    yield
    
    logger.info("Shutting down API...")
    agent_instance = None


app = FastAPI(
    title="AI System Architect API",
    description="Production-ready API untuk generating AI/ML infrastructure architectures",
    version="0.1.0",
    lifespan=lifespan
)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS configuration - more restrictive than before
allowed_origins = get_allowed_origins()

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],  # Restrict to needed methods only
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,  # Cache preflight requests for 10 minutes
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests with timing."""
    start_time = time.time()
    
    # Skip logging for health checks to reduce noise
    if request.url.path == "/health":
        response = await call_next(request)
        return response
    
    response = await call_next(request)
    duration = time.time() - start_time
    
    logger.info(
        f"{request.method} {request.url.path}",
        duration_ms=round(duration * 1000, 2),
        status_code=response.status_code,
        client_host=request.client.host if request.client else "unknown"
    )
    
    return response


def get_agent() -> SystemArchitectAgent:
    """Dependency injection untuk agent instance."""
    if agent_instance is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    return agent_instance


# Custom exception handlers
@app.exception_handler(APIKeyError)
async def api_key_error_handler(request: Request, exc: APIKeyError):
    logger.error(f"API Key error: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Server configuration error", "error": "API_KEY_MISSING"}
    )


@app.exception_handler(APIError)
async def api_error_handler(request: Request, exc: APIError):
    logger.error(f"API error: {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": exc.message, "error": "EXTERNAL_API_ERROR"}
    )


@app.exception_handler(RateLimitError)
async def rate_limit_error_handler(request: Request, exc: RateLimitError):
    headers = {}
    if exc.retry_after:
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": exc.message, "error": "RATE_LIMIT_EXCEEDED"},
        headers=headers
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error", "error": "INTERNAL_ERROR"}
    )


@app.get("/", response_model=dict)
async def root():
    """Root endpoint."""
    settings = get_settings()
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint."""
    from datetime import datetime
    
    settings = get_settings()
    
    components = {
        "agent": "healthy" if agent_instance else "unhealthy",
        "storage": "healthy",
        "models": "healthy" if settings.OPENCODE_API_KEY else "not_configured"
    }
    
    # Overall status is healthy only if all components are healthy
    overall_status = "healthy" if all(c == "healthy" for c in components.values()) else "degraded"
    
    return HealthCheck(
        status=overall_status,
        version=settings.APP_VERSION,
        timestamp=datetime.utcnow(),
        components=components
    )


@app.post("/api/v1/architecture/generate", response_model=ArchitectureOutput)
@limiter.limit("10/minute")  # Rate limit: 10 requests per minute per IP
async def generate_architecture(
    request: Request,
    arch_request: ArchitectureRequest,
    agent: SystemArchitectAgent = Depends(get_agent),
    token: str = Depends(verify_token)
):
    """Generate system architecture dari requirements."""
    try:
        start_time = time.time()
        output = agent.generate_architecture(arch_request)
        duration = time.time() - start_time
        
        logger.info(
            "Architecture generated via API",
            project=arch_request.project_name,
            domain=arch_request.domain,
            duration_ms=round(duration * 1000, 2),
            components_count=len(output.components)
        )
        
        return output
        
    except APIKeyError as e:
        logger.error(f"API key error: {e}")
        raise HTTPException(status_code=503, detail="Service configuration error")
    except APIError as e:
        logger.error(f"API error: {e}")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/v1/architecture/validate")
@limiter.limit("30/minute")
async def validate_architecture(
    request: Request,
    architecture: dict,
    agent: SystemArchitectAgent = Depends(get_agent),
    token: str = Depends(verify_token)
):
    """Validate existing architecture."""
    from ..core.tools import ArchitectureValidator
    
    validator = ArchitectureValidator()
    result = validator.validate(architecture)
    
    return result


@app.get("/api/v1/sessions/{session_id}")
@limiter.limit("60/minute")
async def get_session(
    request: Request,
    session_id: str,
    token: str = Depends(verify_token)
):
    """Get session state."""
    return {
        "session_id": session_id,
        "status": "active",
        "message": "Session management dengan SQLite storage"
    }


def start_api():
    """Start API server."""
    settings = get_settings()
    uvicorn.run(
        "ai_system_architect.app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )


if __name__ == "__main__":
    start_api()

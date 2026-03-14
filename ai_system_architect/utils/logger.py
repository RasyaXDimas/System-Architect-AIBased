"""
Enterprise-lite logging dengan structured logging dan OpenTelemetry compatibility.
"""

import structlog
import logging
import logging.handlers
import sys
import os
from pathlib import Path
from typing import Any, Dict
from .config import get_settings


def setup_logging() -> None:
    """Setup structured logging untuk production."""
    settings = get_settings()
    
    # Setup basic logging
    handlers = [logging.StreamHandler(sys.stdout)]
    
    # Add file handler if enabled
    if settings.LOG_TO_FILE:
        log_dir = Path(settings.LOG_FILE_PATH).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            settings.LOG_FILE_PATH,
            maxBytes=10485760,  # 10MB
            backupCount=5
        )
        handlers.append(file_handler)
    
    logging.basicConfig(
        format="%(message)s",
        handlers=handlers,
        level=getattr(logging, settings.LOG_LEVEL),
    )
    
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if not settings.DEBUG else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get structured logger instance."""
    return structlog.get_logger(name)


class AgentLogger:
    """Logger wrapper untuk agent operations dengan correlation ID."""
    
    def __init__(self, agent_name: str, session_id: str = None):
        self.logger = get_logger(f"agent.{agent_name}")
        self.session_id = session_id or "default"
        self.agent_name = agent_name
    
    def _log(self, level: str, message: str, **kwargs):
        """Log dengan context tambahan."""
        context = {
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            **kwargs
        }
        getattr(self.logger, level)(message, **context)
    
    def info(self, message: str, **kwargs):
        self._log("info", message, **kwargs)
    
    def debug(self, message: str, **kwargs):
        self._log("debug", message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        self._log("warning", message, **kwargs)
    
    def error(self, message: str, **kwargs):
        self._log("error", message, **kwargs)
    
    def log_tool_call(self, tool_name: str, duration_ms: float, success: bool, **kwargs):
        """Log tool call dengan metrics."""
        self.info(
            f"Tool {tool_name} executed",
            tool_name=tool_name,
            duration_ms=duration_ms,
            success=success,
            **kwargs
        )
    
    def log_reasoning_step(self, step_title: str, confidence: float = None, **kwargs):
        """Log reasoning step untuk observability."""
        self.debug(
            f"Reasoning: {step_title}",
            step_title=step_title,
            confidence=confidence,
            **kwargs
        )
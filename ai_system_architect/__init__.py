"""
AI System Architect - Production-ready AI agent for designing enterprise-grade system architectures.

Version: 0.1.0
Author: AI System Architect Team
License: MIT
"""

__version__ = "0.1.0"
__author__ = "AI System Architect Team"
__license__ = "MIT"

from .core.agent import SystemArchitectAgent
from .models.schemas import (
    ArchitectureRequest,
    ArchitectureOutput,
    ComponentSpec,
    CostEstimate,
    RiskAssessment,
)
from .exceptions import (
    ArchitectException,
    APIError,
    APIKeyError,
    ValidationError,
)

__all__ = [
    "__version__",
    "SystemArchitectAgent",
    "ArchitectureRequest",
    "ArchitectureOutput",
    "ComponentSpec",
    "CostEstimate",
    "RiskAssessment",
    "ArchitectException",
    "APIError",
    "APIKeyError",
    "ValidationError",
]

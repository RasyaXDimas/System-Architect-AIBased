"""
Pydantic models for data validation and API contracts.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum


class ArchitecturePattern(str, Enum):
    """System architecture patterns."""
    MICROSERVICES = "microservices"
    MONOLITH = "monolith"
    SERVERLESS = "serverless"
    EVENT_DRIVEN = "event_driven"
    LAYERED = "layered"
    CQRS = "cqrs"
    EVENT_SOURCING = "event_sourcing"
    SPACE_BASED = "space_based"


class CloudProvider(str, Enum):
    """Cloud providers."""
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    MULTI = "multi"
    ON_PREMISE = "on_premise"


class ComplianceStandard(str, Enum):
    """Compliance standards."""
    GDPR = "gdpr"
    HIPAA = "hipaa"
    SOC2 = "soc2"
    PCI_DSS = "pci_dss"
    ISO27001 = "iso27001"


class ScaleLevel(str, Enum):
    """System scale levels."""
    STARTUP = "startup"
    GROWTH = "growth"
    ENTERPRISE = "enterprise"


class ArchitectureRequest(BaseModel):
    """Request model untuk architecture generation."""
    
    project_name: str = Field(..., description="Nama proyek", min_length=3, max_length=100)
    domain: Literal["ai_ml", "fintech", "healthcare", "ecommerce", "iot", "general"] = Field(
        default="ai_ml",
        description="Domain aplikasi"
    )
    description: str = Field(
        ..., 
        description="Deskripsi detail kebutuhan bisnis dan teknis",
        min_length=50
    )
    scale: ScaleLevel = Field(default=ScaleLevel.GROWTH, description="Tingkat skala sistem")
    cloud_provider: CloudProvider = Field(
        default=CloudProvider.AWS,
        description="Cloud provider yang diinginkan"
    )
    compliance: List[ComplianceStandard] = Field(
        default_factory=list,
        description="Standar compliance yang harus dipenuhi"
    )
    budget_constraint: Optional[float] = Field(
        None,
        description="Budget bulanan dalam USD",
        ge=0
    )
    traffic_pattern: Literal["steady", "bursty", "batch"] = Field(
        default="steady",
        description="Pola traffic sistem"
    )
    preferred_stack: Optional[List[str]] = Field(
        default_factory=list,
        description="Teknologi yang diinginkan (opsional)"
    )
    
    @validator('description')
    def validate_description(cls, v):
        if len(v) < 50:
            raise ValueError('Description must be at least 50 characters')
        return v


class ComponentSpec(BaseModel):
    """Spesifikasi komponen sistem."""
    name: str
    type: str
    technology: str
    purpose: str
    scaling_strategy: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)


class CostEstimate(BaseModel):
    """Estimasi biaya infrastructure."""
    service: str
    monthly_cost_usd: float
    usage_pattern: str
    alternatives: Optional[List[Dict[str, Any]]] = None


class RiskAssessment(BaseModel):
    """Assessment risiko."""
    risk: str
    severity: Literal["low", "medium", "high", "critical"]
    probability: Literal["low", "medium", "high"]
    mitigation: str


class ArchitectureOutput(BaseModel):
    """Output lengkap architecture generation."""
    
    project_name: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"
    
    executive_summary: str
    architecture_pattern: ArchitecturePattern
    overview_description: str
    
    components: List[ComponentSpec]
    data_flow: str
    
    tech_stack: Dict[str, List[str]]
    stack_rationale: str
    
    mermaid_diagram: str
    
    cost_estimates: List[CostEstimate]
    total_monthly_cost: float
    cost_optimization_tips: List[str]
    
    security_measures: List[str]
    compliance_mapping: Dict[str, List[str]]
    
    risks: List[RiskAssessment]
    
    roadmap: List[Dict[str, Any]]
    
    # Key recommendations and scaling guidance
    key_recommendations: str = Field(
        default="",
        description="1-2 paragraf saran kunci, rekomendasi, dan tahapan scaling"
    )
    
    reasoning_chain: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)


class SessionState(BaseModel):
    """State untuk session management."""
    session_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity: datetime = Field(default_factory=datetime.utcnow)
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)
    generated_architectures: List[ArchitectureOutput] = Field(default_factory=list)


class HealthCheck(BaseModel):
    """Health check response."""
    status: str
    version: str
    timestamp: datetime
    components: Dict[str, str]
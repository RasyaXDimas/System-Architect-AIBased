"""
Test suite for AI System Architect Agent.
"""

import pytest
from unittest.mock import Mock, patch

from ai_system_architect.core.agent import SystemArchitectAgent
from ai_system_architect.core.tools import ArchitectureValidator, MermaidGenerator
from ai_system_architect.models.schemas import ArchitectureRequest, ScaleLevel, CloudProvider


class TestArchitectureValidator:
    """Test architecture validation engine."""
    
    def test_redundancy_check_pass(self):
        validator = ArchitectureValidator()
        arch = {
            "components": [{"name": "API Replica 1", "type": "service"}],
            "architecture_pattern": "microservices"
        }
        result = validator.validate(arch)
        assert result["score"] >= 80
    
    def test_api_gateway_check(self):
        validator = ArchitectureValidator()
        arch = {"components": [{"name": "API Gateway", "type": "gateway"}]}
        result = validator._api_gateway_check(arch)
        assert result is True


class TestMermaidGenerator:
    """Test Mermaid diagram generation."""
    
    def test_generate_flowchart(self):
        generator = MermaidGenerator()
        components = [{"name": "API", "type": "gateway", "technology": "AWS"}]
        flows = [{"from": "Client", "to": "API", "protocol": "HTTP"}]
        
        diagram = generator.generate_flowchart(components, flows)
        assert "graph TB" in diagram


class TestSystemArchitectAgent:
    """Test main agent functionality."""
    
    def test_build_prompt(self):
        agent = SystemArchitectAgent()
        request = ArchitectureRequest(
            project_name="Test",
            domain="ai_ml",
            description="This is a test description that is definitely longer than fifty characters.",
            scale=ScaleLevel.GROWTH,
            cloud_provider=CloudProvider.AWS
        )
        
        prompt = agent._build_prompt(request)
        assert "Test" in prompt
        assert "ai_ml" in prompt
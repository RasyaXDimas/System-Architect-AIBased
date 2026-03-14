"""
Additional architecture tools dan utilities.
"""

from typing import Dict, List, Any
import json
import re


class ArchitectureValidator:
    """Architecture validation engine dengan rule-based checks."""
    
    def __init__(self):
        self.rules = self._load_validation_rules()
    
    def _load_validation_rules(self) -> List[Dict]:
        """Load validation rules."""
        return [
            {
                "id": "SINGLE_POINT_OF_FAILURE",
                "check": "redundancy_check",
                "severity": "high",
                "message": "Architecture may have single points of failure. Consider multi-AZ deployment."
            },
            {
                "id": "DATABASE_PER_SERVICE",
                "check": "microservices_db_check",
                "severity": "medium",
                "message": "Microservices should ideally have database-per-service pattern."
            },
            {
                "id": "API_GATEWAY",
                "check": "api_gateway_check",
                "severity": "medium",
                "message": "Consider API Gateway untuk external traffic management."
            },
            {
                "id": "CIRCUIT_BREAKER",
                "check": "resilience_check",
                "severity": "medium",
                "message": "Implement circuit breakers untuk external service calls."
            },
            {
                "id": "OBSERVABILITY",
                "check": "monitoring_check",
                "severity": "low",
                "message": "Ensure comprehensive logging, metrics, and distributed tracing."
            }
        ]
    
    def validate(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Validate architecture against rules."""
        findings = []
        
        for rule in self.rules:
            check_method = getattr(self, f"_{rule['check']}", None)
            if check_method:
                passed = check_method(architecture)
                if not passed:
                    findings.append({
                        "rule_id": rule["id"],
                        "severity": rule["severity"],
                        "message": rule["message"]
                    })
        
        return {
            "valid": len([f for f in findings if f["severity"] == "high"]) == 0,
            "score": max(0, 100 - len(findings) * 5),
            "findings": findings,
            "passed": len(self.rules) - len(findings),
            "total": len(self.rules)
        }
    
    def _redundancy_check(self, arch: Dict) -> bool:
        """Check untuk redundancy/multi-AZ."""
        components = arch.get("components", [])
        redundancy_keywords = ["replica", "multi-az", "redundant", "ha", "high-availability"]
        return any(
            any(kw in str(comp).lower() for kw in redundancy_keywords)
            for comp in components
        )
    
    def _microservices_db_check(self, arch: Dict) -> bool:
        """Check database-per-service pattern."""
        if arch.get("architecture_pattern") != "microservices":
            return True
        
        components = arch.get("components", [])
        services = [c for c in components if "service" in c.get("type", "").lower()]
        databases = [c for c in components if any(db in c.get("type", "").lower() for db in ["db", "database", "storage"])]
        
        return len(databases) >= len(services) * 0.5
    
    def _api_gateway_check(self, arch: Dict) -> bool:
        """Check untuk API Gateway presence."""
        components = arch.get("components", [])
        gateway_keywords = ["gateway", "api gateway", "ingress", "load balancer"]
        return any(
            any(kw in comp.get("name", "").lower() for kw in gateway_keywords)
            for comp in components
        )
    
    def _resilience_check(self, arch: Dict) -> bool:
        """Check untuk resilience patterns."""
        arch_str = json.dumps(arch).lower()
        resilience_keywords = ["circuit breaker", "retry", "timeout", "bulkhead", "failover"]
        return any(kw in arch_str for kw in resilience_keywords)
    
    def _monitoring_check(self, arch: Dict) -> bool:
        """Check untuk observability."""
        arch_str = json.dumps(arch).lower()
        monitoring_keywords = ["logging", "metrics", "tracing", "monitoring", "observability", "prometheus", "grafana"]
        return any(kw in arch_str for kw in monitoring_keywords)


class MermaidGenerator:
    """Advanced Mermaid diagram generator."""
    
    def generate_flowchart(self, components: List[Dict], data_flows: List[Dict]) -> str:
        """Generate flowchart diagram."""
        lines = ["graph TB"]
        
        for comp in components:
            node_id = self._sanitize_id(comp["name"])
            tech = comp.get("technology", "Service")
            comp_type = comp.get("type", "compute")
            
            if "database" in comp_type.lower() or "storage" in comp_type.lower():
                lines.append(f'    {node_id}[("{comp["name"]}\\n{tech}")]')
            elif "gateway" in comp_type.lower() or "load" in comp_type.lower():
                lines.append(f'    {node_id}["{comp["name"]}\\n{tech}"]')
            elif "queue" in comp_type.lower() or "stream" in comp_type.lower():
                lines.append(f'    {node_id}[[\"{comp["name"]}\\n{tech}\"]]')
            else:
                lines.append(f'    {node_id}[\"{comp["name"]}\\n{tech}\"]')
        
        lines.append("")
        lines.append("    %% Data Flows")
        for flow in data_flows:
            from_id = self._sanitize_id(flow["from"])
            to_id = self._sanitize_id(flow["to"])
            protocol = flow.get("protocol", "")
            label = f"|{protocol}|" if protocol else ""
            lines.append(f"    {from_id} -->{label} {to_id}")
        
        lines.append("")
        lines.append("    %% Styling")
        lines.append("    classDef compute fill:#e1f5fe,stroke:#01579b")
        lines.append("    classDef database fill:#fff3e0,stroke:#e65100")
        lines.append("    classDef queue fill:#f3e5f5,stroke:#4a148c")
        lines.append("    classDef gateway fill:#e8f5e9,stroke:#1b5e20")
        
        return "\\n".join(lines)
    
    def _sanitize_id(self, name: str) -> str:
        """Sanitize name untuk Mermaid ID."""
        return re.sub(r'[^a-zA-Z0-9_]', '_', name).lower()
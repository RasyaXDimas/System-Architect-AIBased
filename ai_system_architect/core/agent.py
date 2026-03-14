"""
Core AI System Architect Agent - Direct API Version (Works with OpenCode GO)
"""

from typing import Optional, List, Dict, Any
import json
import time
import sys
import requests
from pathlib import Path
from datetime import datetime

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

# Use json-repair for robust JSON parsing
try:
    from json_repair import repair_json
    HAS_JSON_REPAIR = True
except ImportError:
    HAS_JSON_REPAIR = False

# Add parent to path for local imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from utils.config import get_settings
from utils.logger import AgentLogger
from models.schemas import ArchitectureRequest, ArchitectureOutput
from exceptions import APIError, APIKeyError, JSONParseError


class SystemArchitectAgent:
    """
    AI System Architect Agent dengan OpenCode GO API (Direct HTTP calls).
    """
    
    def __init__(self, session_id: str = None):
        self.settings = get_settings()
        self.session_id = session_id or self._generate_session_id()
        self.logger = AgentLogger("SystemArchitect", self.session_id)
        
        self.logger.info("Agent initialized", model=self.settings.PRIMARY_MODEL)
    
    def _generate_session_id(self) -> str:
        import uuid
        return str(uuid.uuid4())[:8]
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.RequestException, APIError)),
        reraise=True
    )
    def _call_api(self, messages: List[Dict], temperature: float = None, max_tokens: int = None) -> str:
        """Direct API call to OpenCode GO with retry logic."""
        # Validate API key before making request
        if not self.settings.OPENCODE_API_KEY:
            raise APIKeyError("OPENCODE_API_KEY is not configured. Please set it in .env file.")
        
        url = f"{self.settings.OPENCODE_BASE_URL}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.OPENCODE_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.settings.PRIMARY_MODEL,
            "messages": messages,
            "temperature": temperature or self.settings.TEMPERATURE,
            "max_tokens": max_tokens or self.settings.MAX_TOKENS,
        }
        
        try:
            # Timeout dari config (default 3 menit)
            timeout = self.settings.REQUEST_TIMEOUT
            self.logger.info(f"Sending request to {url} with model {payload['model']}, timeout={timeout}s")
            response = requests.post(url, headers=headers, json=payload, timeout=timeout)
            response.raise_for_status()
        except requests.HTTPError as e:
            if response.status_code == 401:
                raise APIKeyError("Invalid API key. Please check your OPENCODE_API_KEY.")
            elif response.status_code == 429:
                raise APIError("Rate limit exceeded. Please try again later.", 
                             status_code=429, response_text=response.text)
            else:
                raise APIError(f"API Error: {response.status_code}", 
                             status_code=response.status_code, response_text=response.text)
        except requests.Timeout:
            raise APIError("Request timeout. The API took too long to respond.")
        except requests.RequestException as e:
            raise APIError(f"Network error: {str(e)}")
        
        result = response.json()
        
        # Handle response - kimi-k2.5 uses reasoning field, not content
        if "choices" in result and len(result["choices"]) > 0:
            choice = result["choices"][0]
            message = choice.get("message", {})
            
            # For reasoning models (kimi-k2.5), content is in reasoning field
            reasoning = message.get("reasoning")
            if reasoning:
                return reasoning
            
            # For regular models
            content = message.get("content")
            if content:
                return content
        
        raise APIError(f"No valid response from API", response_text=str(result))
    
    def generate_architecture(self, request: ArchitectureRequest, fast_mode: bool = False) -> ArchitectureOutput:
        """Generate architecture dengan self-repair untuk JSON parsing.
        
        Args:
            request: Architecture request
            fast_mode: If True, use faster model with simpler prompt for quicker generation
        """
        self.logger.info(
            "Starting architecture generation",
            project=request.project_name,
            domain=request.domain,
            scale=request.scale.value,
            fast_mode=fast_mode or self.settings.FAST_MODE
        )
        
        # Use fast mode if enabled in settings or passed as parameter
        use_fast_mode = fast_mode or self.settings.FAST_MODE
        
        if use_fast_mode:
            prompt = self._build_fast_prompt(request)
            max_tokens = 2048  # Shorter for fast mode
            model = self.settings.FALLBACK_MODELS[0] if self.settings.FALLBACK_MODELS else self.settings.PRIMARY_MODEL
        else:
            prompt = self._build_prompt(request)
            max_tokens = self.settings.MAX_TOKENS
            model = self.settings.PRIMARY_MODEL
        
        try:
            start_time = time.time()
            
            # First attempt with improved system prompt
            messages = self._create_json_messages(prompt)
            content = self._call_api(messages, max_tokens=max_tokens)
            
            # Try to parse JSON
            data = self._robust_json_parse(content, attempt=1)
            duration = time.time() - start_time
            
            # Extract JSON - try multiple approaches
            json_str = self._extract_json(content)
            
            # Try parsing with json-repair first (handles corrupted JSON)
            if HAS_JSON_REPAIR:
                try:
                    first_brace = content.find('{')
                    last_brace = content.rfind('}')
                    if first_brace >= 0 and last_brace > first_brace:
                        json_str = content[first_brace:last_brace+1]
                        repaired = repair_json(json_str)
                        data = json.loads(repaired)
                    else:
                        raise ValueError("No JSON found in response")
                except Exception as e:
                    self.logger.error(f"JSON repair failed: {e}, content: {content[:500]}")
                    raise ValueError(f"Could not parse response as JSON: {e}")
            else:
                # Fallback to standard JSON parsing
                try:
                    data = json.loads(json_str)
                except json.JSONDecodeError:
                    first_brace = content.find('{')
                    last_brace = content.rfind('}')
                    if first_brace >= 0 and last_brace > first_brace:
                        json_str = content[first_brace:last_brace+1]
                        data = json.loads(json_str)
                    else:
                        raise ValueError("No JSON found in response")
            
            # Handle if data is a list (JSON array)
            if isinstance(data, list):
                # If it's a list with one dict element, use that
                if len(data) > 0 and isinstance(data[0], dict):
                    data = data[0]
                else:
                    # Generate fallback response
                    self.logger.warning("Model returned list, using fallback architecture")
                    data = self._generate_fallback_architecture(request)
            
            # Normalize field names (model may use wrong field names)
            data = self._normalize_fields(data)
            
            # Smart validation - only fallback if CRITICAL fields are missing
            # For other fields, use intelligent defaults
            critical_fields = ["project_name", "components"]
            missing_critical = [f for f in critical_fields if f not in data or not data[f]]
            
            if missing_critical:
                self.logger.warning(f"Critical fields missing: {missing_critical}, using domain-specific fallback")
                data = self._generate_fallback_architecture(request)
            else:
                # Fill in missing optional fields with intelligent defaults
                data = self._fill_missing_fields(data, request)
            
            # Add generated_at if not present
            if "generated_at" not in data:
                data["generated_at"] = datetime.utcnow().isoformat()
            
            output = ArchitectureOutput(**data)
            
            self.logger.info(
                "Architecture generation completed",
                duration_ms=round(duration * 1000, 2),
                components_count=len(output.components),
                total_cost=output.total_monthly_cost
            )
            
            return output
            
            # If parsing failed, try self-repair
            if data is None:
                self.logger.warning("Initial JSON parse failed, attempting self-repair...")
                data = self._self_repair_json(prompt, content, max_tokens)
            
            # If still None after repair, use fallback
            if data is None:
                self.logger.warning("Self-repair failed, using fallback architecture")
                data = self._generate_fallback_architecture(request)
            
            duration = time.time() - start_time
            
            # Add generated_at if not present
            if "generated_at" not in data:
                data["generated_at"] = datetime.utcnow().isoformat()
            
            output = ArchitectureOutput(**data)
            
            self.logger.info(
                "Architecture generation completed",
                duration_ms=round(duration * 1000, 2),
                components_count=len(output.components),
                total_cost=output.total_monthly_cost
            )
            
            return output
            
        except APIError:
            raise
        except APIKeyError:
            raise
        except Exception as e:
            self.logger.error(f"Architecture generation failed: {e}")
            raise APIError(f"Failed to generate architecture: {str(e)}")
    
    def _extract_json(self, content: str) -> str:
        """Extract JSON from response content."""
        import re
        
        # Try to find JSON block
        json_match = re.search(r'```(?:json)?\s*(.*?)\s*```', content, re.DOTALL)
        if json_match:
            return json_match.group(1)
        
        # Try to find anything that looks like JSON
        json_match = re.search(r'(\{.*\})', content, re.DOTALL)
        if json_match:
            return json_match.group(1)
        
        # Return as-is if no JSON found
        return content
    
    def _normalize_fields(self, data: dict) -> dict:
        """Normalize field names from model response to match schema."""
        
        # Check for nested structure (model may nest everything under project_name or similar)
        # If project_name contains a dict, it means the data is nested
        if "project_name" in data and isinstance(data["project_name"], dict):
            # Flatten nested data
            data = data["project_name"]
        
        # Also check for common wrapper keys
        for wrapper_key in ["architecture", "result", "response", "data", "output"]:
            if wrapper_key in data and isinstance(data[wrapper_key], dict):
                data = data[wrapper_key]
                break
        
        # Valid enum values
        valid_patterns = ["microservices", "monolith", "serverless", "event_driven", "layered", "cqrs", "event_sourcing", "space_based"]
        valid_severity = ["low", "medium", "high", "critical"]
        valid_probability = ["low", "medium", "high"]
        
        # Field mapping for common mistakes
        field_mappings = {
            "summary": "executive_summary",
            "exec_summary": "executive_summary",
            "executive": "executive_summary",
            "overview": "overview_description",
            "description": "overview_description",
            "pattern": "architecture_pattern",
            "arch_pattern": "architecture_pattern",
            "architecture_type": "architecture_pattern",
            "dataflow": "data_flow",
            "flow": "data_flow",
            "techstack": "tech_stack",
            "rationale": "stack_rationale",
            "diagram": "mermaid_diagram",
            "architecture_diagram": "mermaid_diagram",
            "costs": "cost_estimates",
            "cost": "cost_estimates",
            "total_cost": "total_monthly_cost",
            "cost_total": "total_monthly_cost",
            "cost_tips": "cost_optimization_tips",
            "optimization_tips": "cost_optimization_tips",
            "security": "security_measures",
            "security_items": "security_measures",
            "compliance": "compliance_mapping",
            "compliance_items": "compliance_mapping",
            "risk": "risks",
            "identified_risks": "risks",
            "plan": "roadmap",
            "implementation_plan": "roadmap",
        }
        
        normalized = {}
        
        for key, value in data.items():
            new_key = field_mappings.get(key, key)
            
            # Fix enum values
            if new_key == "architecture_pattern" and isinstance(value, str):
                # Extract valid pattern from string
                value_lower = value.lower().replace(" ", "_").replace("-", "_")
                for pattern in valid_patterns:
                    if pattern in value_lower or value_lower in pattern:
                        value = pattern
                        break
                # Default to microservices if not found
                if value not in valid_patterns:
                    value = "microservices"
            
            normalized[new_key] = value
        
        # Normalize components
        if "components" in normalized and isinstance(normalized["components"], list):
            normalized["components"] = self._normalize_components(normalized["components"])
        
        # Normalize risks
        if "risks" in normalized and isinstance(normalized["risks"], list):
            normalized["risks"] = self._normalize_risks(normalized["risks"])
        
        # Normalize tech_stack
        if "tech_stack" in normalized and isinstance(normalized["tech_stack"], dict):
            normalized["tech_stack"] = self._normalize_tech_stack(normalized["tech_stack"])
        
        return normalized
    
    def _normalize_components(self, components: list) -> list:
        """Normalize component structure."""
        component_mappings = {
            "layer": "name",
            "service": "name",
            "component_name": "name",
            "component_type": "type",
            "comp_type": "type",
            "tech": "technology",
            "technology_stack": "technology",
            "desc": "purpose",
            "component_purpose": "purpose",
            "cost_estimate_usd": "cost_estimate",
        }
        
        normalized = []
        for comp in components:
            if not isinstance(comp, dict):
                continue
            
            nc = {}
            for key, value in comp.items():
                new_key = component_mappings.get(key, key)
                nc[new_key] = value
            
            # Ensure required fields exist
            if "name" in nc and "type" in nc and "technology" in nc and "purpose" in nc:
                nc.setdefault("dependencies", [])
                normalized.append(nc)
        
        return normalized
    
    def _normalize_risks(self, risks: list) -> list:
        """Normalize risk structure."""
        risk_mappings = {
            "risk": "risk",
            "risk_description": "risk",
            "description": "risk",
            "severity_level": "severity",
            "risk_severity": "severity",
            "probability_level": "probability",
            "risk_probability": "probability",
            "risk_mitigation": "mitigation",
            "mitigation_strategy": "mitigation",
            "mitigation_plan": "mitigation",
        }
        
        normalized = []
        for risk in risks:
            if not isinstance(risk, dict):
                continue
            
            nr = {}
            for key, value in risk.items():
                new_key = risk_mappings.get(key, key)
                nr[new_key] = value
            
            # Ensure required fields
            if "risk" in nr:
                nr.setdefault("severity", "medium")
                nr.setdefault("probability", "medium")
                nr.setdefault("mitigation", "N/A")
                normalized.append(nr)
        
        return normalized
    
    def _normalize_tech_stack(self, tech_stack: dict) -> dict:
        """Normalize tech stack structure."""
        normalized = {
            "compute": [],
            "database": [],
            "storage": [],
            "networking": []
        }
        
        # Handle various input formats
        for key, value in tech_stack.items():
            if key in normalized and isinstance(value, list):
                normalized[key] = value
            elif key in ["compute_services", "compute_platforms"]:
                normalized["compute"] = value if isinstance(value, list) else []
            elif key in ["database_services", "db"]:
                normalized["database"] = value if isinstance(value, list) else []
            elif key in ["storage_services", "storage"]:
                normalized["storage"] = value if isinstance(value, list) else []
            elif key in ["networking_services", "network"]:
                normalized["networking"] = value if isinstance(value, list) else []
        
        return normalized
    
    def _fill_missing_fields(self, data: dict, request: ArchitectureRequest) -> dict:
        """Fill missing optional fields with intelligent defaults."""
        defaults = {
            "architecture_pattern": "microservices",
            "executive_summary": f"Architecture for {data.get('project_name', request.project_name)}: A {request.scale.value}-scale system designed for {request.domain} on {request.cloud_provider.value}.",
            "overview_description": request.description,
            "data_flow": "Data flows through the system components as designed by the ML model.",
            "tech_stack": {
                "compute": [f"{request.cloud_provider.value} Compute"],
                "database": ["Primary Database"],
                "storage": ["Object Storage"],
                "networking": ["Load Balancer", "API Gateway"]
            },
            "stack_rationale": f"Selected technologies provide optimal performance and cost-efficiency for {request.domain} workloads on {request.cloud_provider.value}.",
            "mermaid_diagram": self._generate_simple_mermaid(data.get('components', [])),
            "cost_estimates": [{"service": "Infrastructure", "monthly_cost_usd": 500, "usage_pattern": "Estimated"}],
            "total_monthly_cost": 500,
            "cost_optimization_tips": [
                "Use auto-scaling to match demand",
                "Implement caching strategies",
                "Monitor and optimize resource usage"
            ],
            "security_measures": [
                "Encryption at rest and in transit",
                "Network isolation with VPC",
                "Regular security audits"
            ],
            "compliance_mapping": {},
            "risks": [
                {
                    "risk": "System scalability under load",
                    "severity": "medium",
                    "probability": "medium",
                    "mitigation": "Implement auto-scaling and load testing"
                }
            ],
            "roadmap": [
                {
                    "phase": "Phase 1: Foundation",
                    "duration": "4 weeks",
                    "tasks": ["Set up infrastructure", "Deploy core services"]
                },
                {
                    "phase": "Phase 2: Enhancement",
                    "duration": "4 weeks",
                    "tasks": ["Add monitoring", "Optimize performance"]
                }
            ],
            "key_recommendations": f"Implementasi {request.project_name} sebaiknya mengikuti arsitektur yang telah didesain dengan memperhatikan best practices security dan scalability. Gunakan managed services untuk mengurangi operational overhead dan implementasikan monitoring serta alerting sejak awal. Pastikan untuk melakukan load testing secara berkala dan optimalkan query database untuk performa terbaik. Tahapan scaling: 1) Current scale - Deploy dengan auto-scaling enabled dan database read replica; 2) Growth scale - Implementasikan caching layer dan CDN, tambahkan application monitoring; 3) Enterprise scale - Multi-region deployment dengan database sharding dan microservices architecture.",
            "generated_at": datetime.utcnow().isoformat(),
            "version": "1.0"
        }
        
        # Fill in missing fields
        for field, default_value in defaults.items():
            if field not in data or not data[field]:
                data[field] = default_value
                self.logger.debug(f"Filled missing field '{field}' with default value")
        
        return data
    
    def _generate_simple_mermaid(self, components: list) -> str:
        """Generate a simple Mermaid diagram from components."""
        if not components:
            return "graph TD\n  A[Client] --> B[API]\n  B --> C[Database]"
        
        lines = ["graph TD"]
        prev = None
        
        for i, comp in enumerate(components[:8]):  # Limit to 8 components for readability
            comp_id = f"C{i}"
            comp_name = comp.get('name', f'Component{i}').replace(' ', '_')
            lines.append(f"  {comp_id}[{comp_name}]")
            
            if prev:
                lines.append(f"  {prev} --> {comp_id}")
            prev = comp_id
        
        return "\\n".join(lines)
    
    def _build_fast_prompt(self, request: ArchitectureRequest) -> str:
        """Build simplified prompt for fast mode generation."""
        compliance_str = ", ".join(c.value.upper() for c in request.compliance) if request.compliance else "None"
        
        return f"""Design a system architecture for:

Project: {request.project_name}
Domain: {request.domain}
Scale: {request.scale.value}
Cloud: {request.cloud_provider.value}
Compliance: {compliance_str}

Description: {request.description}

Generate a simplified architecture with:
- 5-7 key components only
- Basic cost estimates
- Main security measures
- Top 3 risks
- 2-phase roadmap

Respond with valid JSON with fields: project_name, architecture_pattern, executive_summary, components (list with name, type, technology, purpose), data_flow, tech_stack, cost_estimates, total_monthly_cost, security_measures, risks, roadmap, key_recommendations."""
    
    def _create_json_messages(self, prompt: str) -> List[Dict]:
        """Create messages with strong JSON instructions."""
        return [
            {
                "role": "system",
                "content": """You are a JSON generator. Your task is to output ONLY valid, parseable JSON.

CRITICAL RULES:
1. Output MUST start with '{' and end with '}'
2. NO markdown formatting (no ```json blocks)
3. NO explanations before or after JSON
4. NO trailing commas
5. ALL strings must use double quotes
6. Use ASCII characters only in keys
7. Compact JSON (no unnecessary newlines)

If you cannot generate valid JSON, output: {"error": "Failed to generate"}"""
            },
            {
                "role": "user",
                "content": f"Generate valid JSON for this architecture request:\n\n{prompt}\n\nREMEMBER: Output ONLY the JSON object, nothing else."
            }
        ]
    
    def _robust_json_parse(self, content: str, attempt: int = 1) -> Optional[Dict]:
        """Robust JSON parsing dengan multiple strategies."""
        self.logger.debug(f"JSON parse attempt {attempt}")
        
        # Strategy 1: Direct parse
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # Strategy 2: Find JSON between first { and last }
        try:
            first_brace = content.find('{')
            last_brace = content.rfind('}')
            if first_brace >= 0 and last_brace > first_brace:
                json_str = content[first_brace:last_brace+1]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        # Strategy 3: Remove markdown code blocks
        try:
            import re
            # Find content between ```json and ```
            match = re.search(r'```(?:json)?\s*(.*?)\s*```', content, re.DOTALL)
            if match:
                return json.loads(match.group(1))
        except (json.JSONDecodeError, ImportError):
            pass
        
        # Strategy 4: Use json_repair library
        if HAS_JSON_REPAIR:
            try:
                first_brace = content.find('{')
                last_brace = content.rfind('}')
                if first_brace >= 0 and last_brace > first_brace:
                    json_str = content[first_brace:last_brace+1]
                    repaired = repair_json(json_str)
                    return json.loads(repaired)
            except Exception:
                pass
        
        return None
    
    def _self_repair_json(self, original_prompt: str, bad_response: str, max_tokens: int) -> Optional[Dict]:
        """Self-repair: ask LLM to fix the JSON."""
        try:
            self.logger.info("Attempting JSON self-repair...")
            
            repair_messages = [
                {
                    "role": "system",
                    "content": "You are a JSON repair expert. Fix the invalid JSON and return ONLY the corrected JSON."
                },
                {
                    "role": "user",
                    "content": f"""The following response contains invalid JSON. Please extract and fix it.

Original Request: {original_prompt[:200]}...

Invalid Response:
{bad_response[:500]}...

INSTRUCTIONS:
1. Fix any JSON syntax errors (trailing commas, quotes, etc.)
2. Return ONLY the valid JSON object
3. Start with '{{' and end with '}}'
4. No explanations, no markdown, just JSON

Valid JSON:"""
                }
            ]
            
            # Shorter timeout for repair attempt
            url = f"{self.settings.OPENCODE_BASE_URL}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.settings.OPENCODE_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.settings.PRIMARY_MODEL,
                "messages": repair_messages,
                "max_tokens": max_tokens,
                "temperature": 0.1  # Lower temperature for consistency
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                message = result["choices"][0].get("message", {})
                content = message.get("content") or message.get("reasoning", "")
                
                # Try to parse repaired JSON
                data = self._robust_json_parse(content, attempt="repair")
                if data:
                    self.logger.info("Self-repair successful!")
                    return data
                    
        except Exception as e:
            self.logger.error(f"Self-repair failed: {e}")
        
        return None
    
    def _get_domain_guidance(self, domain: str) -> str:
        """Get domain-specific architectural guidance."""
        guidance = {
            "ai_ml": """DOMAIN-SPECIFIC GUIDANCE FOR AI/ML INFRASTRUCTURE:
- Include ML-specific components: Model Registry, Feature Store, Training Pipeline, Inference Endpoint
- Consider data versioning and lineage tracking
- Design for model A/B testing and shadow deployment
- Include monitoring for model drift and data quality
- Consider GPU/TPU compute requirements
- Example components: MLflow/Weights & Biases, Kubeflow Pipelines, Seldon Core, Feast""",
            
            "fintech": """DOMAIN-SPECIFIC GUIDANCE FOR FINTECH:
- Include fraud detection and transaction processing components
- Design for high-frequency trading or payment processing as needed
- Consider PCI-DSS compliance requirements
- Include audit trails and immutable logs
- Design for real-time risk assessment
- Example components: Payment Gateways, Ledger DB, Risk Engine, KYC Service""",
            
            "healthcare": """DOMAIN-SPECIFIC GUIDANCE FOR HEALTHCARE:
- Include HIPAA compliance at every layer
- Design for patient data privacy and consent management
- Consider HL7/FHIR interoperability
- Include audit trails for all data access
- Design for high availability (life-critical systems)
- Example components: EHR Integration, Patient Portal, Claims Processing, Clinical Decision Support""",
            
            "ecommerce": """DOMAIN-SPECIFIC GUIDANCE FOR ECOMMERCE:
- Include product catalog, inventory management, and recommendation engine
- Design for flash sales and high traffic spikes
- Consider multi-tenant architecture for marketplace scenarios
- Include payment processing and order management
- Design for personalization and search
- Example components: Product Search (Elasticsearch), Cart Service, Recommendation Engine, Payment Orchestrator""",
            
            "iot": """DOMAIN-SPECIFIC GUIDANCE FOR IOT:
- Include device management and MQTT broker
- Design for massive scale (millions of devices)
- Consider edge computing and data ingestion pipelines
- Include time-series databases for sensor data
- Design for OTA updates and device security
- Example components: IoT Core/Greengrass, Device Registry, Time-Series DB, Rules Engine""",
            
            "general": """DOMAIN-SPECIFIC GUIDANCE FOR GENERAL APPLICATIONS:
- Focus on scalability and maintainability
- Include standard web application components
- Consider user management and authentication
- Design for API-first architecture
- Include monitoring and observability"""
        }
        return guidance.get(domain, guidance["general"])
    
    def _get_cloud_service_examples(self, provider: str) -> str:
        """Get cloud-specific service examples."""
        examples = {
            "aws": "AWS SageMaker, EKS, Lambda, DynamoDB, S3, EventBridge",
            "gcp": "Google Vertex AI, GKE, Cloud Functions, Firestore, Cloud Storage, Pub/Sub",
            "azure": "Azure ML, AKS, Functions, Cosmos DB, Blob Storage, Event Grid",
            "multi": "AWS SageMaker + GCP BigQuery + Azure Active Directory (hybrid)",
            "on_premise": "Kubernetes, PostgreSQL, MinIO, RabbitMQ"
        }
        return examples.get(provider, examples["aws"])
    
    def _build_prompt(self, request: ArchitectureRequest) -> str:
        """Build structured prompt dengan few-shot examples dan instruksi yang spesifik per domain."""
        compliance_str = ", ".join(c.value.upper() for c in request.compliance) if request.compliance else "None"
        budget_str = f"${request.budget_constraint:,.2f}/month" if request.budget_constraint else "Optimize for cost-effectiveness"
        
        # Domain-specific guidance
        domain_guidance = self._get_domain_guidance(request.domain)
        
        return f"""You are an expert Solutions Architect specializing in {request.domain} systems. 
Design a CUSTOM, SPECIFIC architecture tailored EXACTLY to the requirements below.

PROJECT DETAILS:
- Name: {request.project_name}
- Domain: {request.domain}
- Scale Level: {request.scale.value}
- Cloud Provider: {request.cloud_provider.value}
- Traffic Pattern: {request.traffic_pattern}
- Compliance Requirements: {compliance_str}
- Budget Constraint: {budget_str}

DESCRIPTION:
{request.description}

{domain_guidance}

CRITICAL INSTRUCTIONS:
1. Components MUST be SPECIFIC to the project description - don't use generic templates
2. Use REAL service names from {request.cloud_provider.value} (e.g., {self._get_cloud_service_examples(request.cloud_provider.value)})
3. Architecture pattern MUST fit the use case: {request.domain} with {request.scale.value} scale
4. Data flow should reflect ACTUAL data movement in THIS specific system
5. Cost estimates MUST be realistic for {request.scale.value} scale
6. Risks should be SPECIFIC to this architecture, not generic
7. Roadmap tasks should match the ACTUAL components listed
8. KEY_RECOMMENDATIONS: Write 1-2 paragraphs (4-6 sentences total) containing:
   - Saran implementasi terbaik untuk project ini
   - Rekomendasi optimasi performa dan biaya
   - Tahapan scaling yang jelas dari current scale ke enterprise scale

EXAMPLE OUTPUT STRUCTURE (for reference only - create YOUR OWN custom architecture):
{{
  "project_name": "{request.project_name}",
  "architecture_pattern": "event_driven",
  "executive_summary": "Specific summary for THIS project...",
  "overview_description": "Detailed description of THIS specific architecture...",
  "components": [
    {{
      "name": "SpecificComponentName",
      "type": "service|database|cache|queue|gateway",
      "technology": "Specific {request.cloud_provider.value} Service Name",
      "purpose": "Specific purpose for THIS component in THIS system",
      "dependencies": ["OtherSpecificComponent"]
    }}
  ],
  "data_flow": "Specific data flow description",
  "tech_stack": {{
    "compute": ["Specific service 1", "Specific service 2"],
    "database": ["Specific DB for THIS use case"],
    "storage": ["Specific storage service"],
    "networking": ["Specific networking services"]
  }},
  "stack_rationale": "Why THESE specific technologies for THIS project",
  "mermaid_diagram": "graph TD\\n  A[Specific Component] --> B[Another Component]\\n  ...",
  "cost_estimates": [
    {{"service": "Specific Service", "monthly_cost_usd": 150.00, "usage_pattern": "Specific usage"}}
  ],
  "total_monthly_cost": 1234.56,
  "cost_optimization_tips": ["Specific tip 1", "Specific tip 2"],
  "security_measures": ["Specific security for THIS domain"],
  "compliance_mapping": {{"{request.compliance[0].value if request.compliance else 'gdpr'}": ["Specific compliance measure"]}},
  "risks": [
    {{
      "risk": "Specific risk for THIS architecture",
      "severity": "high|medium|low",
      "probability": "high|medium|low",
      "mitigation": "Specific mitigation strategy"
    }}
  ],
  "roadmap": [
    {{
      "phase": "Phase 1: Specific Phase Name",
      "duration": "X weeks",
      "tasks": ["Specific task 1", "Specific task 2"]
    }}
  ],
  "key_recommendations": "Paragraf 1: Saran implementasi terbaik seperti menggunakan managed services, mengoptimalkan caching strategy, dan menerapkan CI/CD sejak awal. Paragraf 2: Untuk scaling, mulai dari arsitektur current scale dengan auto-scaling enabled, kemudian tambahkan read replicas dan CDN saat traffic meningkat 10x, dan terakhir implementasikan multi-region deployment dengan database sharding untuk enterprise scale."
}}

Respond ONLY with valid JSON matching the schema above. Be CREATIVE and SPECIFIC - do NOT use generic e-commerce templates unless the project is actually e-commerce."""

    def _generate_fallback_architecture(self, request: ArchitectureRequest) -> dict:
        """Generate a domain-specific fallback architecture when API fails."""
        provider = request.cloud_provider.value.upper()
        domain = request.domain
        
        # Get domain-specific template
        return self._get_domain_specific_fallback(request, provider, domain)
    
    def _get_domain_specific_fallback(self, request: ArchitectureRequest, provider: str, domain: str) -> dict:
        """Generate domain-specific fallback architecture."""
        # Cloud service mappings
        cloud_services = {
            "AWS": {
                "compute": "EKS",
                "compute_alt": "ECS Fargate",
                "db": "RDS PostgreSQL",
                "cache": "ElastiCache Redis",
                "queue": "SQS/SNS",
                "storage": "S3",
                "gateway": "API Gateway",
                "lb": "Application Load Balancer"
            },
            "GCP": {
                "compute": "GKE",
                "compute_alt": "Cloud Run",
                "db": "Cloud SQL PostgreSQL",
                "cache": "Memorystore Redis",
                "queue": "Pub/Sub",
                "storage": "Cloud Storage",
                "gateway": "Cloud Endpoints",
                "lb": "Cloud Load Balancing"
            },
            "AZURE": {
                "compute": "AKS",
                "compute_alt": "Container Instances",
                "db": "Azure Database for PostgreSQL",
                "cache": "Azure Cache for Redis",
                "queue": "Service Bus",
                "storage": "Blob Storage",
                "gateway": "API Management",
                "lb": "Application Gateway"
            }
        }
        
        svc = cloud_services.get(provider, cloud_services["AWS"])
        
        # Domain-specific architectures
        if domain == "ai_ml":
            return self._get_ai_ml_fallback(request, provider, svc)
        elif domain == "fintech":
            return self._get_fintech_fallback(request, provider, svc)
        elif domain == "healthcare":
            return self._get_healthcare_fallback(request, provider, svc)
        elif domain == "ecommerce":
            return self._get_ecommerce_fallback(request, provider, svc)
        elif domain == "iot":
            return self._get_iot_fallback(request, provider, svc)
        else:
            return self._get_general_fallback(request, provider, svc)
    
    def _get_ai_ml_fallback(self, request, provider, svc):
        """AI/ML specific fallback architecture."""
        components = [
            {"name": "ML API Gateway", "type": "api_gateway", "technology": svc["gateway"], "purpose": "Route inference requests to appropriate models", "dependencies": []},
            {"name": "Model Serving", "type": "service", "technology": f"{svc['compute']} with KServe/Seldon", "purpose": "Serve ML models with auto-scaling", "dependencies": ["ML API Gateway", "Model Registry"]},
            {"name": "Feature Store", "type": "database", "technology": "Feast on Redis/DynamoDB" if provider == "AWS" else "Feast on Memorystore", "purpose": "Store and serve ML features", "dependencies": []},
            {"name": "Model Registry", "type": "storage", "technology": "MLflow on S3" if provider == "AWS" else "MLflow on GCS", "purpose": "Version and store trained models", "dependencies": []},
            {"name": "Training Pipeline", "type": "service", "technology": f"Kubeflow Pipelines on {svc['compute']}", "purpose": "Orchestrate model training workflows", "dependencies": ["Feature Store", "Model Registry"]},
            {"name": "Data Lake", "type": "storage", "technology": svc["storage"], "purpose": "Store raw training data", "dependencies": []},
            {"name": "Experiment Tracking", "type": "service", "technology": "MLflow Tracking", "purpose": "Track experiments and metrics", "dependencies": []},
            {"name": "Model Monitor", "type": "service", "technology": "Evidently/WhyLabs", "purpose": "Monitor model drift and data quality", "dependencies": ["Model Serving"]}
        ]
        
        if provider == "AWS":
            components.insert(2, {"name": "SageMaker", "type": "service", "technology": "AWS SageMaker", "purpose": "Managed ML training and hosting", "dependencies": []})
        elif provider == "GCP":
            components.insert(2, {"name": "Vertex AI", "type": "service", "technology": "Google Vertex AI", "purpose": "Managed ML platform", "dependencies": []})
        
        return {
            "project_name": request.project_name,
            "architecture_pattern": "event_driven",
            "executive_summary": f"MLOps platform for {request.project_name} enabling model training, versioning, and scalable inference on {provider}",
            "overview_description": request.description,
            "components": components,
            "data_flow": f"Data Scientists → Training Pipeline → Feature Store → Model Registry → Model Serving → ML API Gateway → Applications",
            "tech_stack": {
                "compute": [svc["compute"], "GPU Instances"],
                "database": [svc["db"], svc["cache"], "Feature Store"],
                "storage": [svc["storage"], "Model Registry"],
                "networking": [svc["gateway"], svc["lb"]]
            },
            "stack_rationale": f"MLOps stack on {provider} with managed ML services, feature store for serving, and model registry for versioning",
            "mermaid_diagram": f"""graph TD
    DS[Data Scientists] --> TP[Training Pipeline]
    TP --> FS[Feature Store]
    TP --> MR[Model Registry]
    MR --> MS[Model Serving]
    FS --> MS
    App[Applications] --> GW[{svc['gateway']}]
    GW --> MS
    MS --> Mon[Model Monitor]
    Raw[Raw Data] --> DL[Data Lake]
    DL --> TP""",
            "cost_estimates": [
                {"service": f"{svc['compute']} Cluster", "monthly_cost_usd": 400, "usage_pattern": "GPU instances for training"},
                {"service": "Model Serving", "monthly_cost_usd": 300, "usage_pattern": "Auto-scaling inference"},
                {"service": f"{svc['storage']}", "monthly_cost_usd": 150, "usage_pattern": "Data lake storage"},
                {"service": f"{svc['db']}", "monthly_cost_usd": 200, "usage_pattern": "Feature store backend"},
                {"service": "ML Platform", "monthly_cost_usd": 500, "usage_pattern": "Managed ML services"}
            ],
            "total_monthly_cost": 1550,
            "cost_optimization_tips": [
                "Use spot instances for training workloads",
                "Implement model caching to reduce inference costs",
                "Archive old model versions to cheaper storage",
                "Use auto-scaling with min=0 for dev environments"
            ],
            "security_measures": [
                "Encrypt model artifacts at rest",
                "IAM roles for training vs inference separation",
                "VPC endpoints for private ML API access",
                "Audit logging for model access and predictions"
            ],
            "compliance_mapping": {
                "gdpr": ["Model explainability", "Right to explanation", "Data anonymization"],
                "soc2": ["Model versioning audit", "Access controls", "Change management"]
            },
            "risks": [
                {"risk": "Model drift degrading prediction quality", "severity": "high", "probability": "high", "mitigation": "Automated monitoring with retraining triggers"},
                {"risk": "Training data bias affecting model fairness", "severity": "high", "probability": "medium", "mitigation": "Bias detection pipelines and fairness metrics"},
                {"risk": "High GPU costs for training", "severity": "medium", "probability": "high", "mitigation": "Spot instances and training job scheduling"}
            ],
            "roadmap": [
                {"phase": "Phase 1: Data Platform", "duration": "6 weeks", "tasks": ["Set up data lake", "Implement feature store", "Create data pipelines"]},
                {"phase": "Phase 2: Training Infrastructure", "duration": "4 weeks", "tasks": ["Deploy training pipeline", "Set up model registry", "Configure experiment tracking"]},
                {"phase": "Phase 3: Serving & Monitoring", "duration": "4 weeks", "tasks": ["Deploy model serving", "Implement monitoring", "Set up A/B testing"]}
            ],
            "key_recommendations": f"Untuk {request.project_name}, prioritaskan implementasi feature store sejak awal agar konsistensi data training dan inference terjaga. Gunakan managed ML services seperti SageMaker atau Vertex AI untuk mengurangi operational overhead tim ML. Selalu version-kan model dan implementasikan shadow deployment sebelum production release. Tahapan scaling: 1) Current scale - Gunakan single model endpoint dengan auto-scaling 2-5 instances; 2) Growth scale - Implementasikan multi-model endpoints dengan A/B testing capability dan caching layer untuk frequently accessed features; 3) Enterprise scale - Deploy multi-region model serving dengan edge caching, implementasikan model ensemble, dan gunakan dedicated training clusters dengan spot instances untuk cost efficiency.",
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _get_fintech_fallback(self, request, provider, svc):
        """Fintech specific fallback architecture."""
        components = [
            {"name": "Payment Gateway", "type": "api_gateway", "technology": svc["gateway"], "purpose": "Secure payment processing API", "dependencies": []},
            {"name": "Transaction Service", "type": "service", "technology": f"Java/Go on {svc['compute']}", "purpose": "Process financial transactions", "dependencies": ["Payment Gateway", "Ledger DB"]},
            {"name": "Fraud Detection", "type": "service", "technology": "ML-based real-time scoring", "purpose": "Detect fraudulent transactions", "dependencies": ["Transaction Service", "Feature Store"]},
            {"name": "Ledger DB", "type": "database", "technology": f"Amazon QLDB" if provider == "AWS" else svc["db"], "purpose": "Immutable transaction ledger", "dependencies": []},
            {"name": "Customer Profile", "type": "database", "technology": svc["db"], "purpose": "Store customer KYC data", "dependencies": []},
            {"name": "Risk Engine", "type": "service", "technology": "Rule engine + ML scoring", "purpose": "Real-time risk assessment", "dependencies": ["Customer Profile"]},
            {"name": "Notification Service", "type": "service", "technology": f"Lambda/Functions", "purpose": "Send transaction alerts", "dependencies": [svc["queue"]]},
            {"name": "Audit Log", "type": "storage", "technology": svc["storage"], "purpose": "Immutable audit trails", "dependencies": []}
        ]
        
        return {
            "project_name": request.project_name,
            "architecture_pattern": "event_driven",
            "executive_summary": f"Secure financial transaction platform for {request.project_name} with real-time fraud detection on {provider}",
            "overview_description": request.description,
            "components": components,
            "data_flow": f"Customer → Payment Gateway → Transaction Service → Ledger DB → Audit Log\nTransaction Service → Fraud Detection → Risk Engine",
            "tech_stack": {
                "compute": [svc["compute"], "Lambda/Functions"],
                "database": ["Ledger DB", svc["db"], svc["cache"]],
                "storage": [svc["storage"]],
                "networking": [svc["gateway"], svc["lb"], "PrivateLink/Private Service Connect"]
            },
            "stack_rationale": f"Financial-grade architecture on {provider} with immutable ledger, real-time fraud detection, and PCI-DSS compliance",
            "mermaid_diagram": f"""graph TD
    Cust[Customer] --> PG[{svc['gateway']}]
    PG --> TS[Transaction Service]
    TS --> Ledger[Ledger DB]
    TS --> FD[Fraud Detection]
    FD --> Risk[Risk Engine]
    TS --> Audit[Audit Log]
    TS --> NS[Notification Service]
    NS --> Cust""",
            "cost_estimates": [
                {"service": f"{svc['compute']}", "monthly_cost_usd": 600, "usage_pattern": "High-availability transaction processing"},
                {"service": "Ledger Database", "monthly_cost_usd": 400, "usage_pattern": "Immutable transaction storage"},
                {"service": "Fraud Detection", "monthly_cost_usd": 800, "usage_pattern": "Real-time ML inference"},
                {"service": "API Gateway", "monthly_cost_usd": 300, "usage_pattern": "Payment API traffic"}
            ],
            "total_monthly_cost": 2100,
            "cost_optimization_tips": [
                "Use reserved capacity for predictable transaction volumes",
                "Implement transaction batching where possible",
                "Use caching for customer profiles",
                "Optimize fraud model with feature caching"
            ],
            "security_measures": [
                "End-to-end encryption for all transactions",
                "PCI-DSS compliant infrastructure",
                "Multi-factor authentication for admin",
                "Real-time transaction monitoring",
                "Immutable audit logs with WORM storage"
            ],
            "compliance_mapping": {
                "pci_dss": ["Network segmentation", "Encryption at rest/transit", "Access controls", "Regular scans"],
                "soc2": ["Audit trails", "Change management", "Incident response"]
            },
            "risks": [
                {"risk": "Payment fraud leading to financial loss", "severity": "critical", "probability": "high", "mitigation": "Multi-layer fraud detection with human review"},
                {"risk": "Regulatory non-compliance (PCI-DSS)", "severity": "critical", "probability": "medium", "mitigation": "Regular audits and automated compliance checks"},
                {"risk": "Transaction processing latency", "severity": "high", "probability": "medium", "mitigation": "Caching and regional deployment"}
            ],
            "roadmap": [
                {"phase": "Phase 1: Core Payments", "duration": "8 weeks", "tasks": ["Payment gateway integration", "Transaction service", "Ledger implementation"]},
                {"phase": "Phase 2: Security", "duration": "6 weeks", "tasks": ["Fraud detection ML", "Risk engine", "Audit system"]},
                {"phase": "Phase 3: Compliance", "duration": "4 weeks", "tasks": ["PCI-DSS audit", "Penetration testing", "Compliance documentation"]}
            ],
            "key_recommendations": f"Implementasi {request.project_name} harus mengutamakan immutable ledger untuk semua transaksi finansial dan aktifkan comprehensive audit logging sejak hari pertama. Gunakan multi-layer fraud detection dengan kombinasi rule-based dan ML-based scoring dengan human-in-the-loop untuk transaksi high-risk. Selalu enkripsi data sensitif dan gunakan tokenization untuk payment data. Tahapan scaling: 1) Current scale - Single-region deployment dengan database read replica untuk reporting, implementasikan circuit breaker pattern untuk external payment gateways; 2) Growth scale - Multi-AZ deployment dengan active-active configuration, tambahkan real-time fraud detection dengan sub-100ms latency, implementasikan transaction queuing untuk peak loads; 3) Enterprise scale - Multi-region active-active dengan data residency compliance, implementasikan distributed ledger untuk cross-border transactions, dan deploy dedicated fraud detection cluster dengan custom ML models.",
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _get_healthcare_fallback(self, request, provider, svc):
        """Healthcare specific fallback architecture."""
        components = [
            {"name": "Patient API", "type": "api_gateway", "technology": svc["gateway"], "purpose": "HIPAA-compliant patient data API", "dependencies": []},
            {"name": "EHR Integration", "type": "service", "technology": "FHIR R4 API", "purpose": "Integrate with Electronic Health Records", "dependencies": ["Patient API"]},
            {"name": "Patient DB", "type": "database", "technology": f"Amazon HealthLake" if provider == "AWS" else "Cloud Healthcare API", "purpose": "Store patient health records", "dependencies": []},
            {"name": "Clinical Decision Support", "type": "service", "technology": "ML-based recommendations", "purpose": "Assist clinical decision making", "dependencies": ["Patient DB"]},
            {"name": "Appointment Service", "type": "service", "technology": f"Node.js on {svc['compute']}", "purpose": "Schedule and manage appointments", "dependencies": ["Patient DB", "Notification Queue"]},
            {"name": "Notification Queue", "type": "queue", "technology": svc["queue"], "purpose": "Async notifications", "dependencies": []},
            {"name": "Audit Service", "type": "service", "technology": "Immutable logging", "purpose": "Track all PHI access", "dependencies": [svc["storage"]]},
            {"name": "Patient Portal", "type": "service", "technology": "React + CDN", "purpose": "Patient-facing web application", "dependencies": ["Patient API"]}
        ]
        
        return {
            "project_name": request.project_name,
            "architecture_pattern": "microservices",
            "executive_summary": f"HIPAA-compliant healthcare platform for {request.project_name} with EHR integration on {provider}",
            "overview_description": request.description,
            "components": components,
            "data_flow": f"Patient → Portal → Patient API → EHR Integration → Patient DB\nClinical Staff → Clinical Decision Support → Patient DB",
            "tech_stack": {
                "compute": [svc["compute"]],
                "database": ["HealthLake/FHIR", svc["db"]],
                "storage": [svc["storage"]],
                "networking": [svc["gateway"], "PrivateLink", "VPC"]
            },
            "stack_rationale": f"HIPAA-compliant architecture on {provider} with FHIR support, audit trails, and clinical ML",
            "mermaid_diagram": f"""graph TD
    Patient --> Portal[Patient Portal]
    Portal --> API[{svc['gateway']}]
    API --> EHR[EHR Integration]
    EHR --> DB[Patient DB]
    Clinician --> CDS[Clinical Decision Support]
    CDS --> DB
    API --> Apt[Appointment Service]
    Apt --> NQ[Notification Queue]
    DB --> Audit[Audit Service]""",
            "cost_estimates": [
                {"service": f"{svc['compute']}", "monthly_cost_usd": 500, "usage_pattern": "Healthcare workloads"},
                {"service": "HealthLake/FHIR", "monthly_cost_usd": 600, "usage_pattern": "Patient data storage"},
                {"service": "Audit Storage", "monthly_cost_usd": 200, "usage_pattern": "Compliance logs"},
                {"service": "API Gateway", "monthly_cost_usd": 150, "usage_pattern": "Patient API access"}
            ],
            "total_monthly_cost": 1450,
            "cost_optimization_tips": [
                "Use lifecycle policies for old patient records",
                "Implement tiered storage for audit logs",
                "Optimize FHIR query patterns",
                "Use caching for frequently accessed records"
            ],
            "security_measures": [
                "HIPAA compliance at all layers",
                "End-to-end encryption for PHI",
                "Audit logging for all data access",
                "Role-based access control (RBAC)",
                "Business Associate Agreements (BAAs)"
            ],
            "compliance_mapping": {
                "hipaa": ["Encryption", "Access controls", "Audit trails", "Breach notification"],
                "gdpr": ["Right to deletion", "Data portability", "Consent management"]
            },
            "risks": [
                {"risk": "PHI data breach", "severity": "critical", "probability": "low", "mitigation": "Encryption, access controls, and monitoring"},
                {"risk": "System downtime affecting patient care", "severity": "critical", "probability": "medium", "mitigation": "Multi-AZ deployment and failover"},
                {"risk": "Non-compliance with HIPAA", "severity": "critical", "probability": "low", "mitigation": "Regular compliance audits and automated checks"}
            ],
            "roadmap": [
                {"phase": "Phase 1: Core Platform", "duration": "8 weeks", "tasks": ["FHIR implementation", "Patient database", "Basic API"]},
                {"phase": "Phase 2: Integration", "duration": "6 weeks", "tasks": ["EHR integration", "Clinical decision support", "Patient portal"]},
                {"phase": "Phase 3: Compliance", "duration": "6 weeks", "tasks": ["HIPAA audit", "Security assessment", "BAA documentation"]}
            ],
            "key_recommendations": f"Pengembangan {request.project_name} wajib mengimplementasikan audit trail yang mencatat setiap akses data pasien (PHI) dengan timestamp dan user identification untuk compliance HIPAA. Gunakan FHIR R4 standard untuk interoperability dengan EHR systems yang ada dan implementasikan patient consent management yang granular. Pastikan semua data encryption baik at-rest maupun in-transit dengan key rotation policy. Tahapan scaling: 1) Current scale - Single-region deployment dengan automated backups dan point-in-time recovery, implementasikan role-based access control (RBAC) dengan principle of least privilege; 2) Growth scale - Multi-AZ deployment dengan automatic failover, tambahkan clinical data warehouse untuk analytics, implementasikan real-time patient monitoring integration; 3) Enterprise scale - Multi-region deployment dengan data residency compliance per state/country, implementasikan advanced analytics dengan de-identified data untuk population health management, dan deploy AI-powered clinical decision support dengan explainable AI.",
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _get_ecommerce_fallback(self, request, provider, svc):
        """E-commerce specific fallback architecture (original)."""
        components = [
            {"name": svc["gateway"], "type": "api_gateway", "technology": f"{provider} {svc['gateway']}", "purpose": "Route and manage API requests", "dependencies": []},
            {"name": "Product Catalog", "type": "service", "technology": f"Elasticsearch on {svc['compute']}", "purpose": "Search and browse products", "dependencies": [svc["gateway"], "Product DB"]},
            {"name": "Cart Service", "type": "service", "technology": f"Redis-backed cart on {svc['compute']}", "purpose": "Manage shopping carts", "dependencies": [svc["cache"]]},
            {"name": "Order Service", "type": "service", "technology": f"Event-driven on {svc['compute']}", "purpose": "Process orders", "dependencies": ["Cart Service", "Order DB", svc["queue"]]},
            {"name": "Payment Service", "type": "service", "technology": "Stripe/Adyen integration", "purpose": "Process payments", "dependencies": ["Order Service"]},
            {"name": "Product DB", "type": "database", "technology": svc["db"], "purpose": "Store product data", "dependencies": []},
            {"name": "Order DB", "type": "database", "technology": svc["db"], "purpose": "Store order data", "dependencies": []},
            {"name": "Recommendation Engine", "type": "service", "technology": "ML-based recommendations", "purpose": "Product recommendations", "dependencies": ["Product Catalog", "User Behavior Data"]},
            {"name": "CDN", "type": "cdn", "technology": f"{provider} CDN", "purpose": "Deliver images and static content", "dependencies": [svc["storage"]]}
        ]
        
        return {
            "project_name": request.project_name,
            "architecture_pattern": "microservices",
            "executive_summary": f"Scalable e-commerce platform for {request.project_name} on {provider}",
            "overview_description": request.description,
            "components": components,
            "data_flow": f"Customer → CDN → {svc['gateway']} → Product Catalog/Cart → Order → Payment",
            "tech_stack": {
                "compute": [svc["compute"]],
                "database": [svc["db"], svc["cache"], "Elasticsearch"],
                "storage": [svc["storage"]],
                "networking": [svc["gateway"], "CDN"]
            },
            "stack_rationale": f"E-commerce best practices on {provider} with search, recommendations, and event-driven orders",
            "mermaid_diagram": f"""graph TD
    Customer --> CDN
    CDN --> GW[{svc['gateway']}]
    GW --> PC[Product Catalog]
    GW --> Cart[Cart Service]
    Cart --> Order[Order Service]
    Order --> Payment[Payment Service]
    PC --> Rec[Recommendation Engine]
    PC --> PDB[Product DB]
    Order --> ODB[Order DB]""",
            "cost_estimates": [
                {"service": f"{svc['compute']}", "monthly_cost_usd": 600, "usage_pattern": "Microservices"},
                {"service": "Elasticsearch", "monthly_cost_usd": 300, "usage_pattern": "Product search"},
                {"service": f"{svc['db']}", "monthly_cost_usd": 250, "usage_pattern": "Product & order data"},
                {"service": "CDN", "monthly_cost_usd": 400, "usage_pattern": "Image delivery"}
            ],
            "total_monthly_cost": 1550,
            "cost_optimization_tips": [
                "Use CloudFront/Cloud CDN for image caching",
                "Implement search result caching",
                "Use auto-scaling for traffic spikes",
                "Optimize database queries"
            ],
            "security_measures": [
                "PCI-DSS for payments",
                "WAF for API protection",
                "DDoS protection",
                "Bot detection"
            ],
            "compliance_mapping": {
                "pci_dss": ["Payment processing", "Encryption", "Access controls"]
            },
            "risks": [
                {"risk": "Flash sale traffic overload", "severity": "high", "probability": "high", "mitigation": "Auto-scaling and caching"},
                {"risk": "Payment fraud", "severity": "high", "probability": "medium", "mitigation": "Fraud detection integration"}
            ],
            "roadmap": [
                {"phase": "Phase 1: Catalog", "duration": "6 weeks", "tasks": ["Product database", "Search", "Catalog API"]},
                {"phase": "Phase 2: Commerce", "duration": "6 weeks", "tasks": ["Cart", "Checkout", "Payment integration"]},
                {"phase": "Phase 3: Personalization", "duration": "4 weeks", "tasks": ["Recommendations", "User profiles", "Analytics"]}
            ],
            "key_recommendations": f"Arsitektur {request.project_name} sebaiknya mengimplementasikan event-driven microservices sejak awal untuk menghandle flash sales dan traffic spikes tanik performance degradation. Gunakan Elasticsearch untuk product search dengan autocomplete dan faceted search capability, serta implementasikan Redis caching layer untuk cart dan session management. Integrasikan dengan multiple payment providers untuk redundancy dan lowest transaction fees. Tahapan scaling: 1) Current scale - Monolithic architecture dengan read replicas untuk database, implementasikan CDN untuk static assets dan product images, gunakan auto-scaling untuk application servers; 2) Growth scale - Decompose ke microservices (catalog, cart, order, payment secara terpisah), implementasikan event sourcing untuk order processing, tambahkan real-time inventory management dengan distributed caching; 3) Enterprise scale - Multi-region deployment dengan geo-routing, implementasikan multi-master database untuk write scalability, deploy machine learning models untuk personalization dan dynamic pricing, dan gunakan data lake untuk customer behavior analytics.",
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _get_iot_fallback(self, request, provider, svc):
        """IoT specific fallback architecture."""
        components = [
            {"name": "IoT Gateway", "type": "gateway", "technology": f"AWS IoT Core" if provider == "AWS" else "Cloud IoT Core", "purpose": "Ingest device telemetry", "dependencies": []},
            {"name": "Device Registry", "type": "service", "technology": "IoT Device Management", "purpose": "Manage device identities", "dependencies": []},
            {"name": "Telemetry Pipeline", "type": "service", "technology": f"Kinesis/Dataflow", "purpose": "Stream processing", "dependencies": ["IoT Gateway"]},
            {"name": "Time-Series DB", "type": "database", "technology": f"Timestream" if provider == "AWS" else "Bigtable", "purpose": "Store sensor data", "dependencies": ["Telemetry Pipeline"]},
            {"name": "Rules Engine", "type": "service", "technology": "IoT Rules/Lambda", "purpose": "Process device events", "dependencies": ["IoT Gateway"]},
            {"name": "OTA Update Service", "type": "service", "technology": f"IoT Jobs" if provider == "AWS" else "Device Manager", "purpose": "Firmware updates", "dependencies": ["Device Registry"]},
            {"name": "Alerting Service", "type": "service", "technology": "SNS/PubSub", "purpose": "Device alerts", "dependencies": ["Rules Engine"]},
            {"name": "Device Shadow", "type": "database", "technology": svc["cache"], "purpose": "Device state cache", "dependencies": []}
        ]
        
        return {
            "project_name": request.project_name,
            "architecture_pattern": "event_driven",
            "executive_summary": f"IoT platform for {request.project_name} handling millions of devices on {provider}",
            "overview_description": request.description,
            "components": components,
            "data_flow": f"Devices → IoT Gateway → Telemetry Pipeline → Time-Series DB\nRules Engine → Alerting → Actions",
            "tech_stack": {
                "compute": [svc["compute"], "IoT Core"],
                "database": ["Time-Series DB", svc["cache"]],
                "storage": [svc["storage"]],
                "networking": ["IoT Gateway", "VPC"]
            },
            "stack_rationale": f"IoT-optimized architecture on {provider} with time-series storage, stream processing, and device management",
            "mermaid_diagram": f"""graph TD
    Devices --> IGW[IoT Gateway]
    IGW --> TP[Telemetry Pipeline]
    TP --> TS[Time-Series DB]
    IGW --> RE[Rules Engine]
    RE --> Alert[Alerting Service]
    DR[Device Registry] --> OTA[OTA Update Service]
    RE --> DS[Device Shadow]""",
            "cost_estimates": [
                {"service": "IoT Core", "monthly_cost_usd": 500, "usage_pattern": "1M messages/day"},
                {"service": "Time-Series DB", "monthly_cost_usd": 400, "usage_pattern": "Sensor data storage"},
                {"service": "Stream Processing", "monthly_cost_usd": 300, "usage_pattern": "Real-time analytics"},
                {"service": "Device Management", "monthly_cost_usd": 200, "usage_pattern": "100k devices"}
            ],
            "total_monthly_cost": 1400,
            "cost_optimization_tips": [
                "Batch messages from devices",
                "Use TTL for time-series data",
                "Compress telemetry payloads",
                "Optimize rule engine filters"
            ],
            "security_measures": [
                "Device certificate-based auth",
                "Encrypted device communication",
                "OTA update signing",
                "Device shadow access controls"
            ],
            "compliance_mapping": {
                "gdpr": ["Device data anonymization", "Right to deletion"]
            },
            "risks": [
                {"risk": "DDoS from compromised devices", "severity": "high", "probability": "medium", "mitigation": "Rate limiting and anomaly detection"},
                {"risk": "Firmware update failures", "severity": "medium", "probability": "medium", "mitigation": "Rollback capability and staged rollouts"}
            ],
            "roadmap": [
                {"phase": "Phase 1: Connectivity", "duration": "4 weeks", "tasks": ["IoT Core setup", "Device onboarding", "Basic telemetry"]},
                {"phase": "Phase 2: Processing", "duration": "4 weeks", "tasks": ["Stream processing", "Time-series DB", "Rules engine"]},
                {"phase": "Phase 3: Management", "duration": "4 weeks", "tasks": ["OTA updates", "Device monitoring", "Alerting"]}
            ],
            "key_recommendations": f"Implementasi {request.project_name} harus menggunakan MQTT dengan QoS level yang sesuai untuk reliability dan implementasikan device certificate-based authentication untuk setiap device. Gunakan time-series database untuk telemetry data dengan retention policy yang jelas dan implementasikan edge computing untuk critical decisions yang membutuhkan sub-second latency. Selalu gunakan signed firmware updates dengan rollback capability untuk OTA. Tahapan scaling: 1) Current scale - Single IoT Core endpoint dengan 1000 device limit, time-series DB dengan 30-day retention, implementasikan basic rules engine untuk alerting; 2) Growth scale - Sharded IoT Core endpoints berdasarkan device geography, implementasikan stream processing untuk real-time analytics, tambahkan device shadow untuk offline capability, dan deploy edge gateways untuk local processing; 3) Enterprise scale - Multi-region IoT infrastructure dengan device roaming capability, implementasikan custom ML models di edge devices, deploy dedicated data lake untuk long-term analytics, dan gunakan digital twin technology untuk device simulation dan predictive maintenance.",
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _get_general_fallback(self, request, provider, svc):
        """General purpose fallback architecture."""
        return {
            "project_name": request.project_name,
            "architecture_pattern": "layered",
            "executive_summary": f"Scalable web application for {request.project_name} on {provider}",
            "overview_description": request.description,
            "components": [
                {"name": "Load Balancer", "type": "load_balancer", "technology": svc["lb"], "purpose": "Distribute traffic", "dependencies": []},
                {"name": "Web Application", "type": "service", "technology": f"Containerized app on {svc['compute']}", "purpose": "Main application logic", "dependencies": [svc["lb"], "Database"]},
                {"name": "Database", "type": "database", "technology": svc["db"], "purpose": "Application data", "dependencies": []},
                {"name": "Cache", "type": "cache", "technology": svc["cache"], "purpose": "Performance optimization", "dependencies": []},
                {"name": "Static Storage", "type": "storage", "technology": svc["storage"], "purpose": "Assets and files", "dependencies": []}
            ],
            "data_flow": f"User → {svc['lb']} → Web App → Database/Cache",
            "tech_stack": {
                "compute": [svc["compute"]],
                "database": [svc["db"], svc["cache"]],
                "storage": [svc["storage"]],
                "networking": [svc["lb"]]
            },
            "stack_rationale": f"Standard 3-tier architecture on {provider}",
            "mermaid_diagram": f"""graph TD
    User --> LB[{svc['lb']}]
    LB --> App[Web Application]
    App --> DB[Database]
    App --> Cache
    App --> Storage""",
            "cost_estimates": [
                {"service": f"{svc['compute']}", "monthly_cost_usd": 300, "usage_pattern": "Application hosting"},
                {"service": f"{svc['db']}", "monthly_cost_usd": 200, "usage_pattern": "Database"},
                {"service": f"{svc['storage']}", "monthly_cost_usd": 50, "usage_pattern": "File storage"}
            ],
            "total_monthly_cost": 550,
            "cost_optimization_tips": ["Use auto-scaling", "Enable caching", "Optimize database queries"],
            "security_measures": ["HTTPS everywhere", "Database encryption", "Access controls"],
            "compliance_mapping": {},
            "risks": [{"risk": "Single point of failure", "severity": "medium", "probability": "medium", "mitigation": "Multi-AZ deployment"}],
            "roadmap": [
                {"phase": "Phase 1: MVP", "duration": "4 weeks", "tasks": ["Basic setup", "Database", "Core features"]},
                {"phase": "Phase 2: Scale", "duration": "4 weeks", "tasks": ["Caching", "Monitoring", "Optimization"]}
            ],
            "key_recommendations": f"Pengembangan {request.project_name} sebaiknya mengikuti best practices 12-factor app dengan stateless application design dan externalized configuration sejak awal. Implementasikan CI/CD pipeline dengan automated testing dan deployment serta gunakan infrastructure as code (Terraform/CloudFormation) untuk semua resources. Selalu gunakan managed services untuk database dan caching untuk mengurangi operational overhead. Tahapan scaling: 1) Current scale - Single instance dengan database read replica, implementasikan application caching, dan gunakan CDN untuk static assets; 2) Growth scale - Horizontal scaling dengan load balancer dan auto-scaling group, implementasikan database connection pooling dan query optimization, tambahkan application performance monitoring (APM); 3) Enterprise scale - Multi-region deployment dengan traffic manager, implementasikan database sharding untuk write scalability, deploy microservices architecture untuk components yang berbeda scaling needs, dan gunakan service mesh untuk inter-service communication.",
            "generated_at": datetime.utcnow().isoformat()
        }

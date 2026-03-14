# AGENTS.md - AI Coding Assistant Context

This file provides comprehensive context for AI coding assistants working on the **AI System Architect** project.

---

## 📋 Project Overview

**AI System Architect** is a production-ready AI agent for designing enterprise-grade system architectures, specializing in AI/ML Infrastructure. It uses **Agno framework (v2.5.9)** with **Kimi K2.5** via **Moonshot Direct API**.

### Key Information
- **Version**: 0.1.0
- **Python**: 3.10+
- **Framework**: Agno 2.5.9
- **LLM**: Kimi K2.5 (via OpenCode GO API)
- **UI**: Streamlit 1.40+
- **API**: FastAPI 0.115+ with Rate Limiting & Authentication

### Security Features
- ✅ API Key authentication via Bearer token
- ✅ Rate limiting (10 req/min for generate, 30 req/min for validate)
- ✅ CORS restricted to allowed origins
- ✅ Retry logic with exponential backoff
- ✅ Custom exception handling
- ✅ Non-root Docker user
- ✅ No hardcoded secrets

---

## 🏗️ Architecture Pattern

**Single Agent dengan Modular Tools** (NOT Multi-Agent)

```
SystemArchitectAgent (core/agent.py)
├── Kimi K2.5 via Moonshot API (Direct)
├── NO Storage (Agno 2.5.9 compatibility - agno.storage not available)
└── Tools:
    ├── _generate_mermaid_diagram
    ├── _validate_architecture
    ├── _estimate_cost
    └── _search_best_practices
```

### Why Single Agent?
- Simpler debugging and maintenance
- Sufficient for current use case
- Cost-effective for prototyping

### Production Features
- **Rate Limiting**: 10 requests/minute per IP for generation endpoint
- **Authentication**: Bearer token authentication (optional, enabled via API_BEARER_TOKEN env var)
- **Retry Logic**: 3 attempts with exponential backoff for API calls
- **Error Handling**: Custom exceptions with meaningful error messages
- **Docker Support**: Multi-stage build with non-root user
- **CI/CD**: GitHub Actions for testing, linting, and security scanning

---

## 📁 Project Structure

```
ai_system_architect/
├── app/
│   ├── __init__.py
│   ├── cli.py              # Typer-based CLI
│   ├── main.py            # FastAPI application
│   └── streamlit_app.py   # Streamlit Web UI
├── core/
│   ├── __init__.py
│   ├── agent.py           # SystemArchitectAgent class
│   └── tools.py          # ArchitectureValidator, MermaidGenerator
├── models/
│   ├── __init__.py
│   └── schemas.py         # Pydantic models (ArchitectureRequest, ArchitectureOutput)
├── utils/
│   ├── __init__.py
│   ├── config.py          # Settings (Pydantic BaseSettings)
│   └── logger.py          # Structured logging (structlog)
├── tests/
│   ├── __init__.py
│   └── test_agent.py      # Unit tests
├── services/              # Reserved for external services
├── data/                 # Reserved for data storage
├── scripts/              # Utility scripts
├── pyproject.toml        # Project configuration (hatchling)
├── Makefile             # Build commands
├── .env.example         # Environment template
├── requirements.txt     # Pip dependencies
└── README.md           # User documentation
```

---

## 🔧 Technology Stack

### Core Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| `agno` | >=1.0.0 | Agent framework |
| `openai` | >=1.0.0 | OpenAI SDK (for Moonshot compatibility) |
| `pydantic` | >=2.0.0 | Data validation |
| `pydantic-settings` | >=2.0.0 | Settings management |

### UI/API Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| `streamlit` | >=1.40.0 | Web interface |
| `fastapi` | >=0.115.0 | REST API |
| `uvicorn` | >=0.32.0 | ASGI server |

### Utility Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| `structlog` | >=24.0.0 | Structured logging |
| `python-dotenv` | >=1.0.0 | Environment variables |
| `httpx` | >=0.27.0 | HTTP client |
| `tenacity` | >=9.0.0 | Retry logic |
| `rich` | >=13.0.0 | Terminal formatting |
| `typer` | >=0.13.0 | CLI framework |

---

## 💻 Code Patterns

### 1. Agent Initialization (Agno 2.5.9)

```python
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.tools import tool

agent = Agent(
    model=OpenAIChat(
        id="kimi-k2.5",
        api_key=settings.MOONSHOT_API_KEY,
        base_url="https://api.moonshot.ai/v1",
        temperature=0.6,
        max_tokens=4096
    ),
    name="SystemArchitect",
    instructions=["..."],
    tools=[tool1, tool2],
    response_model=ArchitectureOutput,
    parse_response=True
)
```

### 2. Tool Definition Pattern

```python
@tool
def tool_name(param: type) -> return_type:
    """
    Clear description for LLM.
    
    Args:
        param: Description
    
    Returns:
        Description
    """
    # Implementation
    return {"result": value}
```

### 3. Pydantic Schema Pattern

```python
from pydantic import BaseModel, Field
from typing import List

class ArchitectureOutput(BaseModel):
    project_name: str
    architecture_pattern: str
    components: List[ComponentSpec]
    cost_estimates: List[CostEstimate]
```

### 4. Configuration Pattern

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "AI System Architect"
    MOONSHOT_API_KEY: str = Field(default="")
    
    @validator("MOONSHOT_API_KEY")
    def validate_api_key(cls, v):
        if not v:
            raise ValueError("API key required")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

---

## 🔌 API Endpoints

### Available Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Root information |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/architecture/generate` | Generate architecture |
| `POST` | `/api/v1/architecture/validate` | Validate architecture |
| `GET` | `/api/v1/sessions/{session_id}` | Get session state |

### Request Example

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/architecture/generate",
    json={
        "project_name": "ML Platform",
        "domain": "ai_ml",
        "description": "Real-time ML model serving with batch processing",
        "scale": "growth",
        "cloud_provider": "aws",
        "compliance": ["gdpr"],
        "budget_constraint": 2000,
        "traffic_pattern": "bursty"
    }
)
print(response.json())
```

---

## 🎨 Streamlit UI

### Running the UI

```bash
make run-ui
# or
python -m streamlit run ai_system_architect/app/streamlit_app.py
```

### UI Components

1. **Sidebar Configuration** - Model info, session ID
2. **Input Form** - Project details, domain, scale, cloud provider
3. **Output Display** - Executive summary, components, diagrams, costs, security

---

## 💻 CLI Usage

### Available Commands

```bash
# Generate architecture
ai-architect generate "Project Name" "Description"

# With options
ai-architect generate "Project Name" "Description" \
    --domain ai_ml \
    --scale growth \
    --cloud aws \
    --budget 2000 \
    --output result.json

# Start API server
ai-architect serve --host 0.0.0.0 --port 8000

# Launch Streamlit UI
ai-architect ui --port 8501
```

---

## ⚙️ Environment Variables

### Required
```bash
MOONSHOT_API_KEY     # From https://platform.moonshot.ai/
```

### Optional
```bash
MOONSHOT_BASE_URL    # https://api.moonshot.ai/v1 (default)
PRIMARY_MODEL        # kimi-k2.5 (default)
TEMPERATURE          # 0.6 (default)
MAX_TOKENS          # 4096 (default)
TOP_P               # 0.95 (default)
DEBUG               # false (default)
LOG_LEVEL           # INFO (default)
ENABLE_THINKING     # true (default)
THINKING_BUDGET     # 32000 (default)
```

---

## 🛡️ Safety Boundaries

### NEVER Do
- ❌ Commit `.env` files with real API keys
- ❌ Hardcode API keys in source code
- ❌ Skip input validation on API endpoints
- ❌ Expose sensitive data in logs

### ALWAYS Do
- ✅ Validate API keys before agent initialization
- ✅ Sanitize user inputs (Pydantic validation)
- ✅ Log errors without exposing sensitive data
- ✅ Use environment variables for secrets

---

## 🐛 Debugging Guide

### Common Issues

#### 1. API Key Not Set
```
Error: MOONSHOT_API_KEY is required
Solution: Create .env file with MOONSHOT_API_KEY=your_key
```

#### 2. JSON Parse Error
```
Error: Could not parse response as JSON
Solution: Check LLM response format, ensure response_model is correct
```

#### 3. Import Errors
```
Error: Module not found
Solution: Ensure PYTHONPATH includes project root
```

### Debug Mode
Set `DEBUG=true` in .env to enable verbose logging.

---

## ➕ Adding New Features

### Adding a New Tool

1. Define tool in `core/agent.py`:

```python
@tool
def my_tool(data: str) -> dict:
    """Description for LLM"""
    return {"result": process(data)}
```

2. Add to tools list in `_create_agent()`:

```python
tools=[
    self._generate_mermaid_diagram,
    self._validate_architecture,
    self._estimate_cost,
    self._search_best_practices,
    self.my_tool  # Add here
]
```

### Adding a New Endpoint

Edit `app/main.py`:

```python
@app.post("/api/v1/new-endpoint")
async def new_endpoint(data: Schema):
    return {"result": process(data)}
```

### Adding a New Pydantic Model

Edit `models/schemas.py`:

```python
class NewModel(BaseModel):
    field1: str
    field2: int = Field(default=0)
```

---

## 🧪 Testing Strategy

### Unit Tests
- Test individual tools
- Test Pydantic validation
- Test configuration loading

### Integration Tests
- Test agent with mocked responses
- Test API endpoints

### E2E Tests
- Test full architecture generation flow
- Test CLI commands

### Running Tests

```bash
# All tests
pytest ai_system_architect/tests/ -v

# Specific file
pytest ai_system_architect/tests/test_agent.py -v

# With coverage
pytest ai_system_architect/tests/ --cov=ai_system_architect
```

---

## 📚 Key Commands

```bash
# Run Web UI
make run-ui
# or: python -m streamlit run app/streamlit_app.py

# Run API Server
make run-api
# or: python -m uvicorn app.main:app --reload

# Run CLI
python -m app.cli generate "Project" "Description"

# Testing
make validate

# Development
make install    # Install dependencies
make lint       # Code linting
make clean      # Clean cache
```

---

## 🔗 External Resources

- **Agno Docs**: https://docs.agno.com
- **Moonshot API**: https://platform.moonshot.cn/docs
- **Kimi Models**: https://www.moonshot.cn
- **FastAPI Docs**: https://fastapi.tiangolo.com
- **Streamlit Docs**: https://docs.streamlit.io

---

## 📝 Notes for Developers

1. **API Compatibility**: This project uses Moonshot Direct API (not OpenRouter). The `OpenAIChat` model is used for compatibility with the OpenAI SDK-style API.

2. **No Storage**: Due to Agno 2.5.9 limitations, persistent storage is not implemented. Session data is stored in memory only.

3. **Response Parsing**: The agent uses `parse_response=True` with `response_model=ArchitectureOutput` for automatic JSON parsing.

4. **Mermaid Diagrams**: Generated diagrams use escaped newlines (`\\n`) for compatibility with various renderers.

5. **Cost Estimation**: Uses simplified pricing model. Real costs may vary based on usage patterns and region.

---

*Last updated: 2026-01-14*

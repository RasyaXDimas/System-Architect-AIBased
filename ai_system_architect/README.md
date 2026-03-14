# 🏗️ AI System Architect

<p align="center">
  <a href="https://github.com/yourusername/ai-system-architect">
    <img src="https://img.shields.io/badge/AI-System%20Architect-v0.1.0-blue?style=for-the-badge" alt="Version">
  </a>
  <a href="https://www.python.org/">
    <img src="https://img.shields.io/badge/Python-3.10+-green?style=for-the-badge" alt="Python">
  </a>
  <a href="https://docs.agno.com">
    <img src="https://img.shields.io/badge/Agno-2.5.9-orange?style=for-the-badge" alt="Agno">
  </a>
  <a href="https://platform.moonshot.ai/">
    <img src="https://img.shields.io/badge/Kimi-K2.5-purple?style=for-the-badge" alt="Kimi">
  </a>
</p>

> **AI System Architect** is a production-ready AI agent for designing enterprise-grade system architectures, specializing in AI/ML Infrastructure. Powered by Kimi K2.5 via Moonshot Direct API.

---

## ✨ Features

### Core Capabilities
- **🤖 AI-Powered Architecture Design** - Generate production-ready system architectures using Kimi K2.5
- **📊 Mermaid Diagram Generation** - Automatic architecture visualization
- **💰 Cost Estimation** - AWS/GCP/Azure infrastructure cost analysis
- **🔒 Security Assessment** - GDPR, HIPAA, SOC2, PCI-DSS compliance mapping
- **⚠️ Risk Analysis** - Identify and mitigate architectural risks

### Interface Options
- **🌐 Web UI** - Interactive Streamlit interface
- **🔌 REST API** - FastAPI-powered programmatic access
- **💻 CLI** - Command-line interface for automation

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI System Architect                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │  Streamlit  │  │   FastAPI   │  │        CLI         │ │
│  │     UI      │  │     API     │  │    (Typer)         │ │
│  └──────┬──────┘  └──────┬──────┘  └──────────┬────────┘ │
│         │                 │                      │           │
│         └─────────────────┼──────────────────────┘           │
│                           ▼                                   │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │              SystemArchitectAgent (Agno)               │  │
│  │  ┌─────────────┬─────────────┬─────────────┬───────┐ │  │
│  │  │  Generate   │  Validate   │   Estimate  │ Search│ │  │
│  │  │  Mermaid    │  Architecture│    Cost     │ Best  │ │  │
│  │  │  Diagram    │              │             │Practic│ │  │
│  │  └─────────────┴─────────────┴─────────────┴───────┘ │  │
│  └─────────────────────────────────────────────────────────┘  │
│                           │                                   │
│                           ▼                                   │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │              Kimi K2.5 (Moonshot Direct API)            │  │
│  └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Moonshot API Key ([Get from platform.moonshot.ai](https://platform.moonshot.ai/))

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/ai-system-architect.git
cd ai-system-architect

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -e .

# Copy environment file
cp .env.example .env
```

### Configuration

Edit `.env` file:

```env
# Required
MOONSHOT_API_KEY=your_api_key_here

# Optional (defaults shown)
MOONSHOT_BASE_URL=https://api.moonshot.ai/v1
PRIMARY_MODEL=kimi-k2.5
TEMPERATURE=0.6
MAX_TOKENS=4096
DEBUG=false
LOG_LEVEL=INFO
```

---

## 📖 Usage

### 🌐 Web UI (Recommended)

```bash
make run-ui
# or
python -m streamlit run ai_system_architect/app/streamlit_app.py
```

Then open http://localhost:8501 in your browser.

### 🔌 REST API

```bash
make run-api
# or
python -m uvicorn ai_system_architect.app.main:app --reload
```

API Documentation: http://localhost:8000/docs

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/v1/architecture/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "project_name": "ML Prediction Service",
    "domain": "ai_ml",
    "description": "Real-time ML model serving platform with batch processing capabilities",
    "scale": "growth",
    "cloud_provider": "aws",
    "compliance": ["gdpr"],
    "budget_constraint": 2000,
    "traffic_pattern": "bursty"
  }'
```

### 💻 CLI

```bash
# Basic usage
ai-architect generate "ML Prediction Service" "Real-time ML model serving platform with batch processing"

# With options
ai-architect generate "E-commerce Platform" "Multi-tenant e-commerce system" \
  --domain ecommerce \
  --scale enterprise \
  --cloud aws \
  --budget 5000

# Save output to file
ai-architect generate "My Project" "Description" --output architecture.json --pretty
```

---

## 📚 API Reference

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Root information |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/architecture/generate` | Generate architecture |
| `POST` | `/api/v1/architecture/validate` | Validate architecture |
| `GET` | `/api/v1/sessions/{session_id}` | Get session state |

### Request Schema

```python
{
    "project_name": str,           # Required, 3-100 chars
    "domain": str,                  # ai_ml, fintech, healthcare, ecommerce, iot, general
    "description": str,             # Required, min 50 chars
    "scale": str,                   # startup, growth, enterprise
    "cloud_provider": str,          # aws, gcp, azure, multi, on_premise
    "compliance": List[str],        # gdpr, hipaa, soc2, pci_dss, iso27001
    "budget_constraint": float,     # Monthly budget in USD
    "traffic_pattern": str,         # steady, bursty, batch
    "preferred_stack": List[str]    # Optional technology preferences
}
```

### Response Schema

```python
{
    "project_name": str,
    "architecture_pattern": str,    # microservices, monolith, serverless, event_driven
    "executive_summary": str,
    "overview_description": str,
    "components": [
        {
            "name": str,
            "type": str,
            "technology": str,
            "purpose": str,
            "scaling_strategy": str,
            "dependencies": List[str]
        }
    ],
    "mermaid_diagram": str,
    "cost_estimates": [
        {
            "service": str,
            "monthly_cost_usd": float,
            "usage_pattern": str
        }
    ],
    "total_monthly_cost": float,
    "security_measures": List[str],
    "risks": List[RiskAssessment],
    "roadmap": List[Dict]
}
```

---

## 🛠️ Development

### Running Tests

```bash
make validate
# or
pytest ai_system_architect/tests/ -v
```

### Project Structure

```
ai_system_architect/
├── app/
│   ├── __init__.py
│   ├── cli.py              # Command-line interface
│   ├── main.py            # FastAPI application
│   └── streamlit_app.py   # Web UI
├── core/
│   ├── __init__.py
│   ├── agent.py           # SystemArchitectAgent
│   └── tools.py          # Validation & diagram tools
├── models/
│   ├── __init__.py
│   └── schemas.py         # Pydantic models
├── utils/
│   ├── __init__.py
│   ├── config.py          # Settings management
│   └── logger.py          # Logging utilities
├── tests/
│   ├── __init__.py
│   └── test_agent.py      # Unit tests
├── services/              # External services (reserved)
├── data/                 # Data storage (reserved)
├── scripts/              # Utility scripts
├── pyproject.toml        # Project configuration
└── Makefile              # Build commands
```

---

## 🔧 Available Commands

```bash
# Development
make install          # Install dependencies
make run-ui          # Start Streamlit UI
make run-api         # Start FastAPI server
make validate        # Run tests
make lint            # Code linting

# Utilities
make clean           # Clean cache files
make help            # Show all commands
```

---

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Agno](https://docs.agno.com) - AI Agent Framework
- [Moonshot AI](https://platform.moonshot.ai/) - Kimi Models
- [Streamlit](https://streamlit.io/) - Web UI Framework
- [FastAPI](https://fastapi.tiangolo.com/) - API Framework

---

## 📧 Contact

For issues and feature requests, please open an [issue](https://github.com/yourusername/ai-system-architect/issues).

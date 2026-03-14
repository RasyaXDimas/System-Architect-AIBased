"""
Command-line interface untuk AI System Architect Agent.
"""

import typer
from rich.console import Console
from rich.panel import Panel
from typing import Optional
import json

from ..core.agent import SystemArchitectAgent
from ..models.schemas import ArchitectureRequest, ScaleLevel, CloudProvider
from ..utils.config import validate_critical_settings, get_settings
from ..utils.logger import setup_logging

app = typer.Typer(help="AI System Architect CLI")
console = Console()

@app.command()
def generate(
    project_name: str = typer.Argument(..., help="Nama proyek"),
    description: str = typer.Argument(..., help="Deskripsi proyek"),
    domain: str = typer.Option("ai_ml", help="Domain"),
    scale: str = typer.Option("growth", help="Scale: startup/growth/enterprise"),
    cloud: str = typer.Option("aws", help="Cloud: aws/gcp/azure/multi"),
    budget: Optional[float] = typer.Option(None, help="Monthly budget USD"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file path"),
    pretty: bool = typer.Option(False, "--pretty", "-p", help="Pretty print")
):
    """Generate system architecture dari command line."""
    
    errors = validate_critical_settings()
    if errors:
        console.print(Panel("\n".join([f"❌ {e}" for e in errors]), title="Error", border_style="red"))
        raise typer.Exit(1)
    
    if len(description) < 50:
        console.print("❌ Error: Description must be at least 50 characters")
        raise typer.Exit(1)
    
    setup_logging()
    agent = SystemArchitectAgent()
    
    request = ArchitectureRequest(
        project_name=project_name,
        domain=domain,
        description=description,
        scale=ScaleLevel(scale),
        cloud_provider=CloudProvider(cloud),
        budget_constraint=budget
    )
    
    with console.status("[bold green]Generating..."):
        try:
            result = agent.generate_architecture(request)
        except Exception as e:
            console.print(f"❌ Error: {e}")
            raise typer.Exit(1)
    
    if output:
        with open(output, 'w') as f:
            json.dump(result.dict(), f, indent=2, default=str)
        console.print(f"✅ Saved to {output}")
    
    if pretty or not output:
        console.print(Panel(
            f"[bold]{result.project_name}[/bold]\n"
            f"Pattern: {result.architecture_pattern.value}\n"
            f"Components: {len(result.components)}\n"
            f"Cost: ${result.total_monthly_cost:,.2f}",
            title="Architecture", border_style="green"
        ))
        console.print(result.executive_summary)

@app.command()
def serve(host: str = typer.Option("0.0.0.0"), port: int = typer.Option(8000)):
    """Start API server."""
    import uvicorn
    uvicorn.run("ai_system_architect.app.main:app", host=host, port=port)

@app.command()
def ui(port: int = typer.Option(8501)):
    """Launch Streamlit UI."""
    import subprocess
    import sys
    subprocess.run([sys.executable, "-m", "streamlit", "run", 
                   "ai_system_architect/app/streamlit_app.py", "--server.port", str(port)])

def main():
    app()

if __name__ == "__main__":
    main()
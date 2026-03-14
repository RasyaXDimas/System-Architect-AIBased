"""
Streamlit Web UI for AI System Architect Agent.
Interactive interface untuk architecture generation.
"""

import streamlit as st
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import SystemArchitectAgent
from models.schemas import ArchitectureRequest, ScaleLevel, CloudProvider, ComplianceStandard
from utils.config import validate_critical_settings
from utils.logger import setup_logging

setup_logging()

st.set_page_config(
    page_title="AI System Architect",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: bold; color: #1f77b4; }
    .sub-header { font-size: 1.2rem; color: #666; margin-bottom: 2rem; }
</style>
""", unsafe_allow_html=True)

def initialize_agent():
    """Initialize agent dengan session state."""
    if "agent" not in st.session_state:
        errors = validate_critical_settings()
        if errors:
            st.error("Configuration Error:")
            for error in errors:
                st.error(error)
            st.stop()
        
        st.session_state.agent = SystemArchitectAgent()
        st.session_state.history = []
    return st.session_state.agent

def render_sidebar():
    """Render sidebar configuration."""
    with st.sidebar:
        st.header("⚙️ Configuration")
        st.info("Using: Kimi K2.5 via OpenRouter")
        
        st.subheader("About")
        st.markdown("""
        **AI System Architect** generates production-ready 
        system architecture untuk AI/ML Infrastructure.
        """)
        
        if "agent" in st.session_state:
            st.code(f"Session ID: {st.session_state.agent.session_id}")

def render_input_form():
    """Render main input form."""
    st.markdown('<div class="main-header">🏗️ AI System Architect</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Design production-ready AI/ML infrastructure architectures</div>', unsafe_allow_html=True)
    
    with st.form("architecture_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            project_name = st.text_input("Project Name *", placeholder="e.g., Real-time ML Prediction Platform")
            domain = st.selectbox("Domain *", options=["ai_ml", "fintech", "healthcare", "ecommerce", "iot", "general"])
            scale = st.selectbox("Scale Level", options=["startup", "growth", "enterprise"], index=1)
        
        with col2:
            cloud_provider = st.selectbox("Cloud Provider", options=["aws", "gcp", "azure", "multi"])
            traffic_pattern = st.selectbox("Traffic Pattern", options=["steady", "bursty", "batch"])
            budget = st.number_input("Monthly Budget (USD)", min_value=0, value=0, step=100)
        
        compliance = st.multiselect("Compliance Requirements", options=["gdpr", "hipaa", "soc2", "pci_dss", "iso27001"])
        
        description = st.text_area("Project Description *", placeholder="Describe your project requirements...", height=150)
        
        submitted = st.form_submit_button("🚀 Generate Architecture", use_container_width=True)
        
        if submitted:
            if not project_name or not description:
                st.error("Please fill in all required fields (marked with *)")
                return None
            
            if len(description) < 50:
                st.error("Description must be at least 50 characters")
                return None
            
            return ArchitectureRequest(
                project_name=project_name,
                domain=domain,
                description=description,
                scale=ScaleLevel(scale),
                cloud_provider=CloudProvider(cloud_provider),
                compliance=[ComplianceStandard(c) for c in compliance],
                budget_constraint=budget if budget > 0 else None,
                traffic_pattern=traffic_pattern
            )
    
    return None

def render_architecture_output(output):
    """Render architecture output dengan tabs."""
    st.success("✅ Architecture generated successfully!")
    
    st.header("📋 Executive Summary")
    st.write(output.executive_summary)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Pattern", output.architecture_pattern.value.replace("_", " ").title())
    with col2:
        st.metric("Components", len(output.components))
    with col3:
        st.metric("Monthly Cost", f"${output.total_monthly_cost:,.2f}")
    with col4:
        if output.confidence_score:
            st.metric("Confidence", f"{output.confidence_score:.0%}")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🏗️ Architecture", "💻 Components", "📊 Diagram", "💰 Cost", "🔒 Security"])
    
    with tab1:
        st.subheader("Overview")
        st.write(output.overview_description)
        st.subheader("Technology Stack")
        for layer, techs in output.tech_stack.items():
            st.write(f"**{layer.title()}:** {', '.join(techs)}")
    
    with tab2:
        st.subheader("System Components")
        for comp in output.components:
            with st.expander(f"{comp.name} ({comp.technology})"):
                st.write(f"**Type:** {comp.type}")
                st.write(f"**Purpose:** {comp.purpose}")
                if comp.scaling_strategy:
                    st.caption(f"🔄 Scaling: {comp.scaling_strategy}")
    
    with tab3:
        st.subheader("Architecture Diagram")
        with st.expander("View Mermaid Code"):
            st.code(output.mermaid_diagram, language="mermaid")
        st.info("💡 Copy to https://mermaid.live for visualization")
    
    with tab4:
        st.subheader("Cost Breakdown")
        import pandas as pd
        costs_df = pd.DataFrame([{"Service": c.service, "Cost": c.monthly_cost_usd} for c in output.cost_estimates])
        st.bar_chart(costs_df.set_index("Service"))
        
        st.subheader("💡 Optimization Tips")
        for tip in output.cost_optimization_tips:
            st.write(f"• {tip}")
    
    with tab5:
        st.subheader("Security Measures")
        for measure in output.security_measures:
            st.write(f"✓ {measure}")
        
        st.subheader("Risk Assessment")
        for risk in output.risks:
            color = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(risk.severity, "⚪")
            st.write(f"{color} **{risk.risk}** ({risk.severity})")
            st.caption(f"Mitigation: {risk.mitigation}")
    
    with st.expander("📤 Export Raw JSON"):
        st.json(output.dict())
        json_str = json.dumps(output.dict(), indent=2, default=str)
        st.download_button("Download JSON", json_str, f"{output.project_name.lower().replace(' ', '_')}_architecture.json")

def main():
    """Main Streamlit app."""
    agent = initialize_agent()
    render_sidebar()
    
    request = render_input_form()
    
    if request:
        with st.spinner("🏗️ Generating architecture... (20-30 seconds)"):
            try:
                output = agent.generate_architecture(request)
                render_architecture_output(output)
                st.session_state.history.append({"request": request, "output": output})
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    main()
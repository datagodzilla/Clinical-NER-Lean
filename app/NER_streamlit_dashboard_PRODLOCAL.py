#!/usr/bin/env python3
"""
Simplified Streamlit Dashboard for Gene NER Pipeline Monitoring
Version: Minimal with lazy loading to avoid import issues
"""

import pandas as pd
import streamlit as st
from pathlib import Path
import datetime
import json
import traceback
import sys
from typing import Dict, List, Any, Optional

# Try to import plotly, use fallback if not available
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    px = None
    go = None

# Set page config
st.set_page_config(
    page_title="Gene NER Pipeline Dashboard",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

class SimplifiedGeneNERDashboard:
    """Simplified dashboard class with lazy loading."""
    
    def __init__(self):
        self.reports_dir = Path("reports")
        self._gene_ner_model = None
    def get_gene_ner(self):
        """Lazy-load the gene NER model only when needed."""
        if self._gene_ner_model is not None:
            return self._gene_ner_model
        try:
            import importlib.util
            model_path = Path("src/NER_Gene_pipeline_PRODLOCAL.py")
            if not model_path.exists():
                st.error("Gene NER model file not found: src/NER_Gene_pipeline_PRODLOCAL.py")
                return None
            spec = importlib.util.spec_from_file_location("NER_Gene_pipeline_PRODLOCAL", str(model_path))
            if spec is None or spec.loader is None:
                st.error("Could not load module spec for src/NER_Gene_pipeline_PRODLOCAL.py")
                return None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            if hasattr(module, "RobustPRODLOCALGeneNERPipeline"):
                self._gene_ner_model = module.RobustPRODLOCALGeneNERPipeline()
            else:
                st.error("RobustPRODLOCALGeneNERPipeline class not found in src/NER_Gene_pipeline_PRODLOCAL.py")
                return None
            return self._gene_ner_model
        except Exception as e:
            st.error(f"Failed to load Gene NER model: {e}")
            return None
        
    def run_dashboard(self):
        """Main dashboard execution."""
        # Title and header (increased font size by 15% more)
        st.markdown("<h3 style='color:#ffffff; font-size:2.1528rem; font-weight:600;'>🧬 Gene NER Pipeline Dashboard</h3>", unsafe_allow_html=True)
        st.markdown("<span style='color:#e0e0e0; font-size:1rem;'>Real-time monitoring for Gene Named Entity Recognition</span>", unsafe_allow_html=True)

                # Sidebar
        with st.sidebar:
            st.markdown("<h2 style='color:#ffffff; font-size:1.4625rem; font-weight:600;'>⚙️ Controls</h2>", unsafe_allow_html=True)
            
            # Auto-refresh toggle
            auto_refresh = st.checkbox("Auto-refresh (10s)", value=False)
            
            # Custom button styling and checkbox styling
            st.markdown("""
                <style>
                /* Multiple selectors to target checkbox text with high specificity */
                .stCheckbox > label > span,
                .stCheckbox label span,
                .stCheckbox label,
                div[data-testid="stCheckbox"] label,
                div[data-testid="stCheckbox"] label span,
                .stCheckbox > div > label > span,
                .stCheckbox *,
                label[for*="checkbox"] {
                    color: white !important;
                    font-size: 1rem !important;
                    font-weight: bold !important;
                }
                /* Global checkbox text styling */
                .stCheckbox {
                    color: white !important;
                }
                /* More aggressive checkbox targeting */
                .stCheckbox p, .stCheckbox div, .stCheckbox span {
                    color: white !important;
                }
                /* Text area and slider label styling */
                .stTextArea > label,
                .stTextArea label,
                div[data-testid="stTextArea"] label,
                .stSlider > label,
                .stSlider label,
                div[data-testid="stSlider"] label {
                    color: white !important;
                    font-size: 1rem !important;
                    font-weight: bold !important;
                }
                .stButton > button {
                    background-color: #4CAF50 !important;
                    color: white !important;
                    border: none !important;
                    font-weight: bold !important;
                    font-size: 1rem !important;
                }
                .stButton > button:hover {
                    background-color: #45a049 !important;
                    color: white !important;
                }
                </style>
            """, unsafe_allow_html=True)
            
            if auto_refresh or st.button("🔄 Refresh Data"):
                st.session_state.last_refresh = datetime.datetime.now()
            st.markdown(f"<span style='color:#ffffff; font-weight:bold; font-size:1rem;'>Last Updated:</span> <span style='color:#ffffff; font-size:1rem;'>{st.session_state.last_refresh.strftime('%H:%M:%S')}</span>", unsafe_allow_html=True)
            st.markdown("---")

        # Load reports data
        with st.spinner("Loading reports..."):
            reports_data = self.load_reports_safe()

        # Main content: header with model name, status, and data
        self.show_system_overview(reports_data)
        st.markdown("---")

        # Text box for gene prediction
        st.markdown("<h4 style='color:#ffffff; font-size:1.1rem;'>Paste text below for gene prediction:</h4>", unsafe_allow_html=True)
        input_text = st.text_area("Input Text", value="The BRCA1 gene is associated with breast cancer susceptibility.", height=240)
        confidence_threshold = st.slider("Confidence Threshold", min_value=0.0, max_value=1.0, value=0.5, step=0.05)

        if st.button("🔍 Predict Genes", type="primary"):
            with st.spinner("Running prediction..."):
                gene_ner = self.get_gene_ner()
                if gene_ner:
                    entities = gene_ner.extract_genes_robust(input_text, confidence_threshold=confidence_threshold)
                    # Filter to only gene entities (label contains 'GENE')
                    gene_entities = [e for e in entities if 'GENE' in str(e.get('label', '')).upper()]
                    if gene_entities:
                        st.success(f"Found {len(gene_entities)} gene entities:")
                        for i, entity in enumerate(gene_entities, 1):
                            st.markdown(f"<span style='font-size:0.95rem; color:#ffffff;'><b>{i}. {entity['word']}</b> | Label: {entity.get('label', '')} | Confidence: {entity['confidence']:.3f} | Position: {entity['start']}-{entity['end']}</span>", unsafe_allow_html=True)
                    else:
                        st.info("No gene entities detected in the provided text.")
                else:
                    st.error("Gene NER model not available. Please check the model configuration.")

        st.markdown("---")
        # Removed footer text per user request
    # Removed reference to self._error_logger
    
    def load_reports_safe(self) -> Dict[str, Any]:
        """Safely load reports with error handling."""
        reports_data = {
            "test_reports": [],
            "performance_reports": [],
            "summary_reports": [],
            "error_logs": [],
            "latest_test": None,
            "latest_performance": None,
            "error_summary": None
        }
        
        if not self.reports_dir.exists():
            return reports_data
        
        try:
            # Find all report files
            test_files = list(self.reports_dir.glob("comprehensive_test_*.json"))
            perf_files = list(self.reports_dir.glob("performance_evaluation_*.json"))
            summary_files = list(self.reports_dir.glob("gene_ner_summary_*.txt"))
            error_files = list(self.reports_dir.glob("error_log_*.json"))
            
            # Sort by modification time
            test_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            perf_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            error_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            # Load latest files
            if test_files:
                try:
                    with open(test_files[0], 'r') as f:
                        reports_data["latest_test"] = json.load(f)
                    reports_data["test_reports"] = test_files
                except Exception as e:
                    st.warning(f"Failed to load test report: {e}")
            
            if perf_files:
                try:
                    with open(perf_files[0], 'r') as f:
                        reports_data["latest_performance"] = json.load(f)
                    reports_data["performance_reports"] = perf_files
                except Exception as e:
                    st.warning(f"Failed to load performance report: {e}")
            
            if error_files:
                try:
                    with open(error_files[0], 'r') as f:
                        reports_data["error_summary"] = json.load(f)
                    reports_data["error_logs"] = error_files
                except Exception as e:
                    st.warning(f"Failed to load error logs: {e}")
            
        except Exception as e:
            st.error(f"Error loading reports: {e}")
        
        return reports_data
    
    def show_system_overview(self, reports_data: Dict[str, Any]):
        """Display system overview section."""
        st.markdown("<h2 style='color:#ffffff; font-size:1.4625rem; font-weight:600;'>🖥️ System Overview</h2>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns(3)
        with col1:
            # Model status (check for actual model structure)
            try:
                # Check for the actual model directory structure
                model_base_path = Path("model")
                model_dir = model_base_path / "NER_Gene_Prediction_Model_1.0"
                model_config = model_dir / "model_config.json"
                model_subdir = model_dir / "model"
                tokenizer_subdir = model_dir / "tokenizer"
                
                # Also check if the pipeline file exists
                pipeline_file = Path("src/NER_Gene_pipeline_PRODLOCAL.py")
                
                model_loaded = (model_dir.exists() and 
                              model_config.exists() and 
                              model_subdir.exists() and 
                              tokenizer_subdir.exists() and
                              pipeline_file.exists())
                
                st.markdown(f"<div style='color:#ffffff; font-size:1.125rem;'><strong>Model Status</strong><br/><span style='color:#ffffff;'>{'✅ Ready' if model_loaded else '❌ Not Found'}</span></div>", unsafe_allow_html=True)
            except:
                st.markdown(f"<div style='color:#ffffff; font-size:1.125rem;'><strong>Model Status</strong><br/><span style='color:#ffffff;'>❓ Unknown</span></div>", unsafe_allow_html=True)
        with col2:
            # Recent tests
            test_count = len(reports_data.get("test_reports", []))
            st.markdown(f"<div style='color:#ffffff; font-size:1.125rem;'><strong>Test Reports</strong><br/><span style='color:#ffffff;'>{test_count}</span></div>", unsafe_allow_html=True)
        with col3:
            # Errors
            error_count = len(reports_data.get("error_logs", []))
            if error_count > 0:
                st.markdown(f"<div style='color:#ffffff; font-size:1.125rem;'><strong>Recent Errors</strong><br/><span style='color:#ffffff;'>⚠️ {error_count}</span></div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='color:#ffffff; font-size:1.125rem;'><strong>Recent Errors</strong><br/><span style='color:#ffffff;'>✅ None</span></div>", unsafe_allow_html=True)
    
    def show_quick_test(self):
        """Show quick prediction test section."""
        st.header("🧪 Quick Prediction Test")
        
        # Simple text input
        sample_text = st.text_area(
            "Enter text for gene entity recognition:",
            value="The BRCA1 gene is associated with breast cancer susceptibility.",
            height=100
        )
        
        if st.button("🔍 Run Prediction", type="primary"):
            if sample_text.strip():
                with st.spinner("Running prediction..."):
                    try:
                        gene_ner = self.get_gene_ner()
                        if gene_ner:
                            # Run prediction
                            entities = gene_ner.predict_entities(sample_text)
                            
                            if entities:
                                st.success(f"Found {len(entities)} entities:")
                                
                                # Display results
                                for i, entity in enumerate(entities, 1):
                                    col1, col2, col3 = st.columns([2, 1, 1])
                                    with col1:
                                        st.write(f"**{i}. {entity['entity']}**")
                                    with col2:
                                        st.write(f"Confidence: {entity['confidence']:.3f}")
                                    with col3:
                                        st.write(f"Position: {entity['start']}-{entity['end']}")
                            else:
                                st.info("No gene entities detected in the provided text.")
                        else:
                            st.error("Gene NER model not available. Please check the model configuration.")
                    
                    except Exception as e:
                        st.error(f"Prediction failed: {str(e)}")
                        st.error("This might be due to model loading issues. Check the logs for details.")
            else:
                st.warning("Please enter some text to analyze.")
    
    def show_reports_browser(self, reports_data: Dict[str, Any]):
        """Show reports browser section."""
        st.header("📊 Reports Browser")
        
        tab1, tab2, tab3 = st.tabs(["Test Reports", "Performance Reports", "Error Logs"])
        
        with tab1:
            test_reports = reports_data.get("test_reports", [])
            def run_dashboard(self):
                """Main dashboard execution."""
                st.markdown("<h3 style='color:#ffffff; font-size:1.3rem; font-weight:600;'>🧬 Gene NER Pipeline Dashboard</h3>", unsafe_allow_html=True)
                st.markdown("<span style='color:#e0e0e0; font-size:1rem;'>Real-time monitoring for Gene Named Entity Recognition</span>", unsafe_allow_html=True)

                with st.sidebar:
                    st.markdown("<h2 style='color:#ffffff; font-size:1.4625rem; font-weight:600;'>⚙️ Controls</h2>", unsafe_allow_html=True)
                    
                    # Custom button styling and checkbox styling
                    st.markdown("""
                        <style>
                        .stCheckbox > label > span {
                            color: white !important;
                            font-size: 1.25rem !important;
                            font-weight: bold !important;
                        }
                        .stButton > button {
                            background-color: #4CAF50 !important;
                            color: white !important;
                            border: none !important;
                            font-weight: bold !important;
                            font-size: 1rem !important;
                        }
                        .stButton > button:hover {
                            background-color: #45a049 !important;
                            color: white !important;
                        }
                        </style>
                    """, unsafe_allow_html=True)
                    
                    if st.button("🔄 Refresh Data"):
                        st.session_state.last_refresh = datetime.datetime.now()
                        st.rerun()
                    st.markdown(f"<span style='color:#ffffff; font-weight:bold; font-size:1rem;'>Last Updated:</span> <span style='color:#ffffff; font-size:1rem;'>{st.session_state.last_refresh.strftime('%H:%M:%S')}</span>", unsafe_allow_html=True)
                    st.markdown("---")
                    st.markdown("<h3 style='color:#ffffff; font-size:1.25rem; font-weight:600;'>📋 Environment</h3>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#ffffff; font-size:1.25rem;'>**Python:** {sys.version.split()[0]}</span>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#ffffff; font-size:1.25rem;'>**Streamlit:** {st.__version__}</span>", unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#ffffff; font-size:1.25rem;'>**Plotly:** {'✅ Available' if PLOTLY_AVAILABLE else '❌ Not Available'}</span>", unsafe_allow_html=True)

                with st.spinner("Loading reports..."):
                    reports_data = self.load_reports_safe()

                self.show_system_overview(reports_data)
                st.markdown("---")

                st.markdown("<h4 style='color:#fafafa; font-size:1.1rem;'>Paste text below for gene prediction:</h4>", unsafe_allow_html=True)
                input_text = st.text_area("Input Text", value="The BRCA1 gene is associated with breast cancer susceptibility.", height=240)
                confidence_threshold = st.slider("Confidence Threshold", min_value=0.0, max_value=1.0, value=0.5, step=0.05)

                if st.button("🔍 Predict Genes", type="primary"):
                    with st.spinner("Running prediction..."):
                        gene_ner = self.get_gene_ner()
                        if gene_ner:
                            entities = gene_ner.predict_entities(input_text, confidence_threshold=confidence_threshold)
                            if entities:
                                st.success(f"Found {len(entities)} gene entities:")
                                for i, entity in enumerate(entities, 1):
                                    st.markdown(f"<span style='font-size:0.95rem;'><b>{i}. {entity['entity']}</b> | Confidence: {entity['confidence']:.3f} | Position: {entity['start']}-{entity['end']}</span>", unsafe_allow_html=True)
                            else:
                                st.info("No gene entities detected in the provided text.")
                        else:
                            st.error("Gene NER model not available. Please check the model configuration.")

                st.markdown("---")
                # Removed footer text per user request
        # Sidebar
        with st.sidebar:
            st.markdown("<h2 style='color:#ffffff; font-size:1.4625rem; font-weight:600;'>⚙️ Controls</h2>", unsafe_allow_html=True)
            
            # Custom button styling and checkbox styling
            st.markdown("""
                <style>
                .stCheckbox > label > span {
                    color: white !important;
                    font-size: 1.25rem !important;
                    font-weight: bold !important;
                }
                .stButton > button {
                    background-color: #4CAF50 !important;
                    color: white !important;
                    border: none !important;
                    font-weight: bold !important;
                    font-size: 1rem !important;
                }
                .stButton > button:hover {
                    background-color: #45a049 !important;
                    color: white !important;
                }
                </style>
            """, unsafe_allow_html=True)
            
            if st.button("🔄 Refresh Data"):
                st.session_state.last_refresh = datetime.datetime.now()
                st.rerun()
            
            st.markdown(f"<span style='color:#ffffff; font-weight:bold; font-size:1rem;'>Last Updated:</span> <span style='color:#ffffff; font-size:1rem;'>{st.session_state.last_refresh.strftime('%H:%M:%S')}</span>", unsafe_allow_html=True)
            
            # Environment info
            st.markdown("---")
            st.markdown("<h3 style='color:#ffffff; font-size:1.25rem; font-weight:600;'>📋 Environment</h3>", unsafe_allow_html=True)
            st.markdown(f"<span style='color:#ffffff; font-size:1.25rem;'>**Python:** {sys.version.split()[0]}</span>", unsafe_allow_html=True)
            st.markdown(f"<span style='color:#ffffff; font-size:1.25rem;'>**Streamlit:** {st.__version__}</span>", unsafe_allow_html=True)
            st.markdown(f"<span style='color:#ffffff; font-size:1.25rem;'>**Plotly:** {'✅ Available' if PLOTLY_AVAILABLE else '❌ Not Available'}</span>", unsafe_allow_html=True)
        
        # Load reports data
        with st.spinner("Loading reports..."):
            reports_data = self.load_reports_safe()
        
        # Main content
        self.show_system_overview(reports_data)
        
        st.markdown("---")
        
        # Create main tabs
        tab1, tab2, tab3 = st.tabs(["🧪 Quick Test", "📊 Reports", "ℹ️ About"])
        
        with tab1:
            self.show_quick_test()
        
        with tab2:
            self.show_reports_browser(reports_data)
        
        with tab3:
            st.header("ℹ️ About This Dashboard")
            st.markdown("""
            This is a simplified version of the Gene NER Pipeline Dashboard designed to:
            
            - **Monitor** the status of your gene entity recognition pipeline
            - **Test** predictions on custom text input
            - **Browse** historical reports and error logs
            - **Track** system performance and health
            
            ### Features:
            - ✅ Lazy loading of ML models (loads only when needed)
            - ✅ Error-resistant design with graceful fallbacks
            - ✅ Real-time prediction testing
            - ✅ Historical report browsing
            - ✅ System status monitoring
            
            ### Technical Notes:
            - This version uses lazy loading to avoid blocking imports
            - Models are loaded only when actually needed for predictions
            - All visualizations work with or without plotly installed
            
            ### Usage:
            1. Use the **Quick Test** tab to test predictions on sample text
            2. Check the **Reports** tab to browse historical analysis
            3. Monitor system health in the **System Overview** section
            """)
        
        # Footer
        st.markdown("---")
        # Removed footer text per user request

def main():
    """Main application entry point."""
    # Set dark theme via custom CSS with better contrast, remove top toolbar, and center content
    st.markdown("""
        <style>
        /* Remove Streamlit's top toolbar and header that covers content */
        header[data-testid="stHeader"] { display: none !important; }
        .stApp > header { display: none !important; }
        div[data-testid="stToolbar"] { display: none !important; }
        div[data-testid="stDecoration"] { display: none !important; }
        div[data-testid="stStatusWidget"] { display: none !important; }
        
        /* Remove top margin and padding */
        .block-container { padding-top: 1rem !important; }
        .element-container { margin-top: 0rem !important; }
        .stApp > div:first-child { margin-top: 0rem !important; padding-top: 0rem !important; }
        .main > div:first-child { padding-top: 0rem !important; }
        
        /* Center the main content */
        .main .block-container {
            max-width: 1200px !important;
            margin: 0 auto !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }
        
        /* Dark theme styling */
        body, .stApp { background-color: #181818 !important; color: #ffffff !important; }
        .stMarkdown h3, .stMarkdown span, .stMarkdown p { color: #ffffff !important; }
        .stHeader, .stSidebar, .stTabs, .stButton, .stMetric { background-color: #222 !important; color: #ffffff !important; }
        .stTextInput > div > div > input { background-color: #333 !important; color: #ffffff !important; }
        .stTextArea > div > div > textarea { background-color: #333 !important; color: #ffffff !important; }
        .stSelectbox > div > div > div { background-color: #333 !important; color: #ffffff !important; }
        .stSlider > div > div > div > div { color: #ffffff !important; }
        </style>
    """, unsafe_allow_html=True)
    # Initialize last_refresh in session_state if not present
    if "last_refresh" not in st.session_state:
        st.session_state.last_refresh = datetime.datetime.now()
    try:
        dashboard = SimplifiedGeneNERDashboard()
        dashboard.run_dashboard()
    except Exception as e:
        st.error(f"Dashboard initialization failed: {e}")
        st.error("Please check the logs and ensure all dependencies are properly installed.")
        st.code(traceback.format_exc())

if __name__ == "__main__":
    main()

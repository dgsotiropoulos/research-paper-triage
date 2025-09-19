#!/usr/bin/env python3
"""
Research Paper Triage System
University of Peloponnese - Department of Electrical and Computer Engineering
Dr. Dimitris G. Sotiropoulos, Assistaant Professor

Professional multiobjective paper recommendation system for academic research
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import json
import io
import base64

# Core imports with error handling
try:
    import plotly.express as px
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False
    st.warning("⚠️  Plotly not available - visualizations will use basic charts")

# Import our custom modules with error handling
try:
    from paper_extractor import PaperExtractor
    HAS_PAPER_EXTRACTOR = True
except Exception as e:
    st.error(f"⚠️  Paper extractor module issue: {e}")
    HAS_PAPER_EXTRACTOR = False

try:
    from scoring_engine import ScoringEngine
    HAS_SCORING_ENGINE = True
except Exception as e:
    st.error(f"⚠️  Scoring engine module issue: {e}")
    HAS_SCORING_ENGINE = False

try:
    from config_manager import ConfigManager
    HAS_CONFIG_MANAGER = True
except Exception as e:
    st.error(f"⚠️  Config manager module issue: {e}")
    HAS_CONFIG_MANAGER = False

try:
    from gui_components import GUIComponents
    HAS_GUI_COMPONENTS = True
except Exception as e:
    st.error(f"⚠️  GUI components module issue: {e}")
    HAS_GUI_COMPONENTS = False

try:
    import utils
    HAS_UTILS = True
except Exception as e:
    st.error(f"⚠️  Utils module issue: {e}")
    HAS_UTILS = False

# Page config
st.set_page_config(
    page_title="Research Paper Triage | University of Peloponnese",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Professional University CSS Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    .main-header {
        background: linear-gradient(135deg, #1e3d59 0%, #2980b9 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        color: white;
        box-shadow: 0 8px 16px rgba(30, 61, 89, 0.2);
        position: relative;
        overflow: hidden;
    }
    
    .main-header::before {
        content: '';
        position: absolute;
        top: -50%;
        right: -50%;
        width: 100%;
        height: 100%;
        background: linear-gradient(45deg, transparent 30%, rgba(255,255,255,0.1) 50%, transparent 70%);
        transform: rotate(45deg);
    }
    
    .university-info {
        display: flex;
        align-items: center;
        margin-bottom: 1.5rem;
        position: relative;
        z-index: 1;
    }
    
    .logo-container {
        margin-right: 2rem;
        background: white;
        border-radius: 50%;
        padding: 10px;
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        width: 100px;
        height: 100px;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    .university-details h1 {
        color: white;
        margin-bottom: 0.5rem;
        font-weight: 700;
        font-size: 2.2rem;
        text-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .university-details h2 {
        color: rgba(255,255,255,0.9);
        margin-bottom: 0.3rem;
        font-weight: 500;
        font-size: 1.1rem;
    }
    
    .university-details p {
        color: rgba(255,255,255,0.8);
        margin: 0;
        font-size: 0.95rem;
    }
    
    .app-title {
        text-align: center;
        position: relative;
        z-index: 1;
        margin-top: 1rem;
    }
    
    .app-title h1 {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
        text-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .app-title p {
        font-size: 1.1rem;
        opacity: 0.9;
        font-style: italic;
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 5px solid #3498db;
        margin: 1rem 0;
        box-shadow: 0 4px 8px rgba(0,0,0,0.06);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 16px rgba(0,0,0,0.1);
    }
    
    .priority-a {
        border-left-color: #1e3d59 !important;
        background: linear-gradient(135deg, #fff 0%, #f8fafc 100%);
    }
    
    .priority-b {
        border-left-color: #2980b9 !important;
        background: linear-gradient(135deg, #fff 0%, #f1f5f9 100%);
    }
    
    .priority-c {
        border-left-color: #3498db !important;
        background: linear-gradient(135deg, #fff 0%, #f8fafc 100%);
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #1e3d59 0%, #2980b9 100%);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1.2rem;
        transition: all 0.2s ease;
        box-shadow: 0 2px 4px rgba(30, 61, 89, 0.2);
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(30, 61, 89, 0.3);
    }
    
    .stDownloadButton > button {
        background: linear-gradient(135deg, #2980b9 0%, #3498db 100%);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1.2rem;
        transition: all 0.2s ease;
        box-shadow: 0 2px 4px rgba(41, 128, 185, 0.2);
    }
    
    .stDownloadButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(41, 128, 185, 0.3);
    }
    
    .decorative-line {
        height: 3px;
        background: linear-gradient(90deg, transparent 0%, #3498db 20%, #2980b9 50%, #1e3d59 80%, transparent 100%);
        margin: 2rem auto;
        width: 60%;
        border-radius: 2px;
    }
    
    .section-header {
        color: #1e3d59;
        font-weight: 600;
        border-bottom: 2px solid #e8f4f8;
        padding-bottom: 0.5rem;
        margin-bottom: 1.5rem;
    }
</style>
""", unsafe_allow_html=True)

class ResearchTriageApp:
    def __init__(self):
        # Initialize modules with fallback classes
        if HAS_CONFIG_MANAGER:
            self.config_manager = ConfigManager()
        else:
            self.config_manager = self._create_fallback_config_manager()
        
        if HAS_PAPER_EXTRACTOR:
            self.paper_extractor = PaperExtractor()
        else:
            self.paper_extractor = self._create_fallback_paper_extractor()
        
        if HAS_SCORING_ENGINE:
            self.scoring_engine = ScoringEngine()
        else:
            self.scoring_engine = self._create_fallback_scoring_engine()
        
        if HAS_GUI_COMPONENTS:
            self.gui_components = GUIComponents()
        else:
            self.gui_components = None
        
        # Initialize session state
        if 'papers' not in st.session_state:
            st.session_state.papers = []
        if 'config' not in st.session_state:
            st.session_state.config = self.config_manager.get_default_config()
        if 'scored_papers' not in st.session_state:
            st.session_state.scored_papers = []
    
    def _create_fallback_config_manager(self):
        """Create fallback config manager with engineering research focus"""
        class FallbackConfigManager:
            def get_default_config(self):
                return {
                    "filters": {
                        "global_optimization": [
                            "global optimization", "branch and bound", "interval arithmetic",
                            "trust region", "bfgs", "quasi newton", "evolutionary algorithm"
                        ],
                        "uncertainty_quantification": [
                            "uncertainty quantification", "interval analysis", "prediction interval",
                            "uncertainty propagation", "robust analysis", "monte carlo"
                        ],
                        "composite_materials": [
                            "composite materials", "aircraft component", "fuselage panel",
                            "mechanical properties", "sustainability assessment", "digital twin"
                        ],
                        "neural_network_training": [
                            "neural network training", "backpropagation", "conjugate gradient",
                            "spectral method", "optimization for ml"
                        ],
                        "numerical_methods": [
                            "numerical analysis", "polynomial systems", "scientific computing",
                            "interval methods", "validated numerics"
                        ],
                        "mcdm": [
                            "multi criteria decision making", "ranking methods", "sustainability metrics",
                            "algorithm comparison", "performance evaluation"
                        ]
                    },
                    "weights": {
                        "title_weight": 3.0,
                        "abstract_weight": 1.0,
                        "category_weight": 0.5,
                        "relevance_threshold": 4.0
                    }
                }
            
            def save_config(self, config):
                st.warning("Configuration saving not available - configuration will not persist")
                return False
        
        return FallbackConfigManager()
    
    def _create_fallback_paper_extractor(self):
        """Create fallback paper extractor"""
        class FallbackPaperExtractor:
            def extract_from_email(self, content):
                st.warning("Email parsing not available - using demonstration papers")
                return self._create_demo_papers()
            
            def search_online(self, query, sources, max_results, date_filter):
                st.warning("Online search not available - using demonstration papers")
                return self._create_demo_papers()
            
            def _create_demo_papers(self):
                from dataclasses import dataclass
                
                @dataclass
                class Paper:
                    number: str = ""
                    arxiv_id: str = ""
                    category: str = ""
                    score: str = "0.0"
                    title: str = ""
                    authors: str = ""
                    comments: str = ""
                    abstract: str = ""
                    arxiv_link: str = ""
                    pdf_link: str = ""
                    published_date: str = ""
                    source: str = "demo"
                
                return [
                    Paper(
                        arxiv_id="demo.001",
                        title="Neural Networks for Uncertainty Quantification in Engineering Systems",
                        authors="Demo Author, A. Researcher",
                        abstract="This demonstration paper presents neural network approaches for uncertainty quantification in complex engineering systems. We develop novel methods for propagating uncertainty through nonlinear models.",
                        category="cs.LG",
                        arxiv_link="https://arxiv.org/abs/demo.001",
                        source="demo"
                    ),
                    Paper(
                        arxiv_id="demo.002", 
                        title="Global Optimization Methods for Composite Material Design",
                        authors="B. Engineer, C. Scientist",
                        abstract="This paper demonstrates global optimization techniques applied to composite material design problems. We focus on multi-objective approaches for engineering applications.",
                        category="math.OC",
                        arxiv_link="https://arxiv.org/abs/demo.002",
                        source="demo"
                    )
                ]
        
        return FallbackPaperExtractor()
    
    def _create_fallback_scoring_engine(self):
        """Create fallback scoring engine"""
        class FallbackScoringEngine:
            def score_papers(self, papers, config):
                st.info("Using simplified scoring - full multiobjective analysis not available")
                scored_papers = []
                
                for paper in papers:
                    # Simple keyword-based scoring
                    title_words = paper.title.lower().split()
                    abstract_words = paper.abstract.lower().split() if paper.abstract else []
                    
                    relevance_score = 0
                    filter_scores = {}
                    
                    for filter_name, keywords in config.get('filters', {}).items():
                        filter_score = 0
                        for keyword in keywords:
                            if keyword.lower() in ' '.join(title_words):
                                filter_score += 3.0
                            elif keyword.lower() in ' '.join(abstract_words):
                                filter_score += 1.0
                        filter_scores[filter_name] = min(filter_score, 5.0)
                        relevance_score = max(relevance_score, filter_score)
                    
                    # Multidimensional scores
                    scores = {
                        'relevance': min(relevance_score, 5.0),
                        'novelty': min(2.5 + (relevance_score * 0.3), 5.0),
                        'tool_value': min(2.0 + (relevance_score * 0.2), 5.0),
                        'reproducibility': 3.0,
                        'impact': min(2.5 + (relevance_score * 0.25), 5.0)
                    }
                    
                    scored_papers.append({
                        'paper': paper,
                        'filter_scores': filter_scores,
                        'overall_scores': scores,
                        'total_relevance': relevance_score,
                        'composite_score': sum(scores.values()) / len(scores)
                    })
                
                # Sort by relevance
                scored_papers.sort(key=lambda x: x['total_relevance'], reverse=True)
                return scored_papers
        
        return FallbackScoringEngine()

    def render_header(self):
        """Render professional university header - FIXED VERSION"""
        
        # Method 1: Try with logo
        logo_html = ""
        try:
            with open("logo_uop.png", "rb") as f:
                logo_data = base64.b64encode(f.read()).decode()
                logo_html = f'<div class="logo-container"><img src="data:image/png;base64,{logo_data}" width="100" height="100" style="border-radius: 50%;"></div>'
        except:
            # Method 2: Fallback without logo
            logo_html = '<div class="logo-container" style="background: white; border-radius: 50%; width: 80px; height: 80px; display: flex; align-items: center; justify-content: center; color: #1e3d59; font-weight: bold;">UOP</div>'
        
        # Render header HTML
        header_html = f"""
        <div class="main-header">
            <div class="university-info">
                {logo_html}
                <div class="university-details">
                    <h1>University of Peloponnese</h1>
                    <h2>Faculty of Engineering</h2>
                    <p>Department of Electrical and Computer Engineering</p>
                    <p>Dimitris G. Sotiropoulos, Assistant Professor</p>
                </div>
            </div>
            <div class="app-title">
                <h1>Research Paper Triage System</h1>
                <p>Multiobjective AI-powered paper recommendation engine</p>
            </div>
        </div>
        """
        
        st.markdown(header_html, unsafe_allow_html=True)

    def render_sidebar(self):
        """Render sidebar with configuration options"""
        st.sidebar.header("⚙️ Configuration")
        
        # Research Interests Configurator
        with st.sidebar.expander("🔬 Research Interests", expanded=True):
            config = st.session_state.config
            
            # User-friendly research interest input
            st.subheader("Define Research Areas")
            
            areas = {}
            for area_name, keywords in config['filters'].items():
                st.markdown(f"**{area_name.replace('_', ' ').title()}**")
                
                # Current keywords display
                current_keywords = ', '.join(keywords[:4])  # Show first 4
                if len(keywords) > 4:
                    current_keywords += f" ... (+{len(keywords)-4} more)"
                
                st.caption(f"Current: {current_keywords}")
                
                # Input for new keywords
                new_keywords = st.text_area(
                    f"Keywords for {area_name.replace('_', ' ')}",
                    value=', '.join(keywords),
                    key=f"keywords_{area_name}",
                    height=50
                )
                areas[area_name] = [k.strip() for k in new_keywords.split(',') if k.strip()]
            
            if st.button("💾 Save Configuration"):
                config['filters'] = areas
                self.config_manager.save_config(config)
                st.session_state.config = config
                st.success("Configuration saved!")
        
        # Scoring Weights
        with st.sidebar.expander("⚖️ Scoring Parameters", expanded=False):
            st.subheader("Adjust Scoring Weights")
            
            weights = config.get('weights', {
                'title_weight': 3.0,
                'abstract_weight': 1.0,
                'category_weight': 0.5,
                'relevance_threshold': 4.0
            })
            
            weights['title_weight'] = st.slider("Title Keywords Weight", 1.0, 5.0, weights['title_weight'])
            weights['abstract_weight'] = st.slider("Abstract Keywords Weight", 0.5, 3.0, weights['abstract_weight'])
            weights['category_weight'] = st.slider("Category Keywords Weight", 0.1, 1.0, weights['category_weight'])
            weights['relevance_threshold'] = st.slider("Priority A Threshold", 2.0, 5.0, weights['relevance_threshold'])
            
            config['weights'] = weights
            st.session_state.config = config

    def render_data_input(self):
        """Render data input section"""
        st.markdown('<h2 class="section-header">📄 Paper Input</h2>', unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["📧 Upload Email", "🌐 Online Search"])
        
        with tab1:
            st.subheader("Upload IArxiv Email File")
            uploaded_file = st.file_uploader(
                "Choose your IArxiv email file (.eml)",
                type=['eml', 'txt'],
                help="Upload the daily IArxiv email file for paper extraction"
            )
            
            if uploaded_file is not None:
                # Clear previous results first
                st.session_state.scored_papers = []
                
                with st.spinner("Extracting papers from email..."):
                    content = uploaded_file.read().decode('utf-8')
                    papers = self.paper_extractor.extract_from_email(content)
                    st.session_state.papers = papers
                    
                if papers:
                    st.success(f"✅ Successfully extracted {len(papers)} papers from email!")
                else:
                    st.warning("No papers found in email. Please check the file format.")
                
                # Show sample
                if papers:
                    with st.expander("📋 Paper Preview (First 3)"):
                        for i, paper in enumerate(papers[:3]):
                            st.write(f"**{i+1}. {paper.title}**")
                            st.caption(f"arXiv:{paper.arxiv_id} | Category: {paper.category}")
        
        with tab2:
            st.subheader("Search Online Sources")
            
            col1, col2 = st.columns(2)
            with col1:
                query = st.text_input(
                    "Search Query", 
                    placeholder="neural networks uncertainty quantification"
                )
                max_results = st.number_input(
                    "Maximum Results", 
                    min_value=10, 
                    max_value=200, 
                    value=50
                )
                
            with col2:
                sources = st.multiselect(
                    "Sources to Search",
                    ["ArXiv", "Google Scholar"],
                    default=["ArXiv"],
                    help="Select which academic sources to search"
                )
                date_filter = st.selectbox(
                    "Date Range", 
                    ["Last month", "Last week", "Last 3 months", "Last year"]
                )
            
            if st.button("🔍 Search Online Sources", key="online_search"):
                if query:
                    # Clear previous results
                    st.session_state.papers = []
                    st.session_state.scored_papers = []
                    
                    with st.spinner("Searching online sources..."):
                        papers = self.paper_extractor.search_online(
                            query=query,
                            sources=sources,
                            max_results=max_results,
                            date_filter=date_filter
                        )
                        st.session_state.papers = papers
                    
                    if papers:
                        st.success(f"✅ Found {len(papers)} papers online!")
                        
                        # Source breakdown
                        source_counts = {}
                        for paper in papers:
                            source = getattr(paper, 'source', 'unknown')
                            source_counts[source] = source_counts.get(source, 0) + 1
                        
                        if len(source_counts) > 1:
                            breakdown = ", ".join([f"{count} from {source}" for source, count in source_counts.items()])
                            st.info(f"📊 Source breakdown: {breakdown}")
                    else:
                        st.warning("No papers found. Try different keywords or date range.")
                else:
                    st.error("Please enter a search query")

    def render_analysis_results(self):
        """Render analysis results with visualizations"""
        if not st.session_state.papers:
            st.info("👆 Please upload papers or search online first")
            return
        
        st.markdown('<h2 class="section-header">🎯 Analysis Results</h2>', unsafe_allow_html=True)
        
        # Analysis controls
        col1, col2 = st.columns([3, 1])
        with col1:
            run_button = st.button("🚀 Run Multiobjective Analysis", key="run_analysis", type="primary")
        with col2:
            if st.button("🔄 Clear Results", key="clear_results"):
                st.session_state.scored_papers = []
                st.success("Analysis results cleared!")
                st.rerun()
        
        # Run analysis
        if run_button:
            with st.spinner("Running multiobjective triage analysis..."):
                scored_papers = self.scoring_engine.score_papers(
                    st.session_state.papers,
                    st.session_state.config
                )
                st.session_state.scored_papers = scored_papers
        
        if not st.session_state.scored_papers:
            st.info("Click 'Run Multiobjective Analysis' to see results")
            return
        
        scored_papers = st.session_state.scored_papers
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        threshold = st.session_state.config['weights']['relevance_threshold']
        priority_a = [p for p in scored_papers if p['total_relevance'] >= threshold]
        priority_b = [p for p in scored_papers if 3.0 <= p['total_relevance'] < threshold]
        
        with col1:
            st.metric("📊 Total Papers", len(scored_papers))
        with col2:
            st.metric("🔥 Priority A", len(priority_a))
        with col3:
            st.metric("⚡ Priority B", len(priority_b))
        with col4:
            avg_relevance = sum(p['total_relevance'] for p in scored_papers)/len(scored_papers)
            st.metric("📈 Avg Relevance", f"{avg_relevance:.1f}")
        
        # Add decorative line
        st.markdown('<div class="decorative-line"></div>', unsafe_allow_html=True)
        
        # Priority results
        self.render_priority_results(scored_papers)

    def render_priority_results(self, scored_papers):
        """Render priority-based results"""
        st.subheader("🏆 Priority Classification Results")
        
        # Sort by relevance score
        scored_papers.sort(key=lambda x: x['total_relevance'], reverse=True)
        
        threshold = st.session_state.config['weights']['relevance_threshold']
        priority_a = [p for p in scored_papers if p['total_relevance'] >= threshold]
        priority_b = [p for p in scored_papers if 3.0 <= p['total_relevance'] < threshold]
        priority_c = [p for p in scored_papers if p['total_relevance'] < 3.0]
        
        # Priority A - Must Read
        if priority_a:
            st.markdown("### 🔥 Priority A - Must Read Papers")
            for i, paper_data in enumerate(priority_a[:8]):  # Top 8
                self.render_paper_card(paper_data, f"A{i+1}", "priority-a")
        
        # Priority B - High Relevance  
        if priority_b:
            with st.expander("⚡ Priority B - High Relevance Papers", expanded=False):
                for i, paper_data in enumerate(priority_b[:12]):  # Top 12
                    self.render_paper_card(paper_data, f"B{i+1}", "priority-b")
        
        # Priority C - Moderate Interest
        if priority_c:
            with st.expander("📋 Priority C - Moderate Interest Papers", expanded=False):
                for i, paper_data in enumerate(priority_c[:10]):  # Top 10
                    self.render_paper_card(paper_data, f"C{i+1}", "priority-c")
        
        # Export functionality - FIXED
        st.markdown('<div class="decorative-line"></div>', unsafe_allow_html=True)
        st.subheader("📥 Export Results")
        
        # Prepare export data
        export_data = self._prepare_export_data(scored_papers)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # CSV Export
            csv_data = pd.DataFrame(export_data).to_csv(index=False)
            st.download_button(
                label="📊 Download CSV",
                data=csv_data,
                file_name=f"research_triage_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                key="download_csv"
            )
        
        with col2:
            # JSON Export
            json_data = json.dumps(export_data, indent=2)
            st.download_button(
                label="📋 Download JSON", 
                data=json_data,
                file_name=f"research_triage_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                key="download_json"
            )
        
        with col3:
            # Markdown Report Export
            if self.gui_components:
                markdown_report = self.gui_components.generate_markdown_report(scored_papers, st.session_state.config)
            else:
                markdown_report = self._generate_simple_markdown_report(scored_papers)
            
            st.download_button(
                label="📄 Download Report",
                data=markdown_report,
                file_name=f"research_triage_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                key="download_markdown"
            )

    def _prepare_export_data(self, scored_papers):
        """Prepare data for export"""
        export_data = []
        threshold = st.session_state.config['weights']['relevance_threshold']
        
        for paper_data in scored_papers:
            paper = paper_data['paper']
            scores = paper_data['overall_scores']
            
            # Determine priority
            if paper_data['total_relevance'] >= threshold:
                priority = 'A'
            elif paper_data['total_relevance'] >= 3.0:
                priority = 'B' 
            else:
                priority = 'C'
            
            export_data.append({
                'Priority': priority,
                'ArXiv_ID': paper.arxiv_id,
                'Title': paper.title,
                'Authors': paper.authors,
                'Category': paper.category,
                'Relevance_Score': round(scores['relevance'], 2),
                'Novelty_Score': round(scores['novelty'], 2),
                'Tool_Value_Score': round(scores['tool_value'], 2),
                'Reproducibility_Score': round(scores['reproducibility'], 2),
                'Impact_Score': round(scores['impact'], 2),
                'Total_Relevance': round(paper_data['total_relevance'], 2),
                'Composite_Score': round(paper_data['composite_score'], 2),
                'ArXiv_Link': f"https://arxiv.org/abs/{paper.arxiv_id}",
                'PDF_Link': f"https://arxiv.org/pdf/{paper.arxiv_id}.pdf"
            })
        
        return export_data

    def _generate_simple_markdown_report(self, scored_papers):
        """Generate simple markdown report fallback"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        threshold = st.session_state.config['weights']['relevance_threshold']
        
        priority_a = [p for p in scored_papers if p['total_relevance'] >= threshold]
        priority_b = [p for p in scored_papers if 3.0 <= p['total_relevance'] < threshold]
        
        report = f"""# Research Paper Triage Report

**University of Peloponnese - Department of Electrical and Computer Engineering**  
**Generated:** {timestamp}  
**Total Papers Analyzed:** {len(scored_papers)}

## Executive Summary

- **Priority A (Must Read):** {len(priority_a)} papers
- **Priority B (High Relevance):** {len(priority_b)} papers  
- **Average Relevance Score:** {sum(p['total_relevance'] for p in scored_papers)/len(scored_papers):.2f}

## Priority A Papers

"""
        
        for i, paper_data in enumerate(priority_a[:10]):
            paper = paper_data['paper']
            scores = paper_data['overall_scores']
            
            report += f"""### A{i+1}. {paper.title}

- **ArXiv ID:** [{paper.arxiv_id}](https://arxiv.org/abs/{paper.arxiv_id})
- **Authors:** {paper.authors}
- **Category:** {paper.category}
- **Scores:** Relevance={scores['relevance']:.1f}, Novelty={scores['novelty']:.1f}, Impact={scores['impact']:.1f}

"""
        
        return report

    def render_paper_card(self, paper_data, priority_label, css_class):
        """Render individual paper card"""
        paper = paper_data['paper']
        scores = paper_data['overall_scores']
        
        st.markdown(f"""
        <div class="metric-card {css_class}">
            <h4>{priority_label}. {paper.title}</h4>
            <p><strong>ArXiv ID:</strong> <a href="https://arxiv.org/abs/{paper.arxiv_id}" target="_blank">{paper.arxiv_id}</a> | 
               <strong>Category:</strong> {paper.category}</p>
            <p><strong>Authors:</strong> {paper.authors}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Multidimensional scores display
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("Relevance", f"{scores['relevance']:.1f}")
        with col2:
            st.metric("Novelty", f"{scores['novelty']:.1f}")
        with col3:
            st.metric("Tool Value", f"{scores['tool_value']:.1f}")
        with col4:
            st.metric("Reproducibility", f"{scores['reproducibility']:.1f}")
        with col5:
            st.metric("Impact", f"{scores['impact']:.1f}")
        
        # Abstract and analysis
        with st.expander("📄 Abstract & Filter Analysis"):
            st.write("**Abstract:**")
            st.write(paper.abstract)
            
            st.write("**Matching Research Areas:**")
            active_filters = [(name, score) for name, score in paper_data['filter_scores'].items() if score > 0]
            if active_filters:
                for filter_name, score in active_filters:
                    st.write(f"• {filter_name.replace('_', ' ').title()}: {score:.1f}/5.0")
            else:
                st.write("• No strong filter matches detected")

    def run(self):
        """Main application runner"""
        self.render_header()
        self.render_sidebar()
        self.render_data_input()
        self.render_analysis_results()

# Run the application
if __name__ == "__main__":
    app = ResearchTriageApp()
    app.run()

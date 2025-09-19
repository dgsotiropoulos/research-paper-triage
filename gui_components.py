#!/usr/bin/env python3
"""
GUI Components Module
Professional UI components and helper functions για Streamlit interface
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Dict, List, Any, Optional
import base64
from datetime import datetime
import io

class GUIComponents:
    """
    Professional UI components για Research Triage App
    """
    
    def __init__(self):
        self.colors = {
            'primary': '#667eea',
            'secondary': '#764ba2', 
            'success': '#27ae60',
            'warning': '#f39c12',
            'danger': '#e74c3c',
            'info': '#3498db',
            'light': '#f8f9fa',
            'dark': '#2c3e50'
        }
    
    def render_metrics_dashboard(self, evaluated_papers: List[Dict], config: Dict) -> None:
        """Render comprehensive metrics dashboard"""
        if not evaluated_papers:
            st.info("No papers to analyze yet")
            return
        
        # Calculate key metrics
        total_papers = len(evaluated_papers)
        threshold = config.get('weights', {}).get('relevance_threshold', 4.0)
        
        priority_a = [p for p in evaluated_papers if p['total_relevance'] >= threshold]
        priority_b = [p for p in evaluated_papers if 3.0 <= p['total_relevance'] < threshold]
        
        avg_relevance = sum(p['total_relevance'] for p in evaluated_papers) / total_papers
        avg_composite = sum(p['composite_score'] for p in evaluated_papers) / total_papers
        
        # Top row metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="📚 Total Papers",
                value=total_papers,
                help="Total number of papers analyzed"
            )
        
        with col2:
            st.metric(
                label="🔥 Priority A",
                value=len(priority_a),
                delta=f"{len(priority_a)/total_papers*100:.1f}%",
                help=f"Papers with relevance ≥ {threshold}"
            )
        
        with col3:
            st.metric(
                label="⚡ Priority B", 
                value=len(priority_b),
                delta=f"{len(priority_b)/total_papers*100:.1f}%",
                help="Papers with relevance 3.0-3.9"
            )
        
        with col4:
            st.metric(
                label="📊 Avg Relevance",
                value=f"{avg_relevance:.2f}",
                delta=f"Composite: {avg_composite:.2f}",
                help="Average relevance and composite scores"
            )
        
        # Second row - filter effectiveness
        st.subheader("🎯 Filter Effectiveness")
        
        filter_stats = self._calculate_filter_statistics(evaluated_papers)
        
        if filter_stats:
            cols = st.columns(len(filter_stats))
            
            for i, (filter_name, stats) in enumerate(filter_stats.items()):
                with cols[i % len(cols)]:
                    display_name = filter_name.replace('_', ' ').title()
                    
                    # Color-code based on effectiveness
                    if stats['avg_score'] >= 2.0:
                        delta_color = "normal"
                    elif stats['avg_score'] >= 1.0:
                        delta_color = "off"
                    else:
                        delta_color = "inverse"
                    
                    st.metric(
                        label=f"🔍 {display_name}",
                        value=f"{stats['matches']}",
                        delta=f"Avg: {stats['avg_score']:.1f}",
                        delta_color=delta_color,
                        help=f"Papers matching this filter"
                    )
    
    def render_score_distribution_chart(self, evaluated_papers: List[Dict]) -> None:
        """Render score distribution visualization"""
        if not evaluated_papers:
            return
        
        # Prepare data
        relevance_scores = [p['total_relevance'] for p in evaluated_papers]
        composite_scores = [p['composite_score'] for p in evaluated_papers]
        
        # Create subplot
        fig = go.Figure()
        
        # Relevance distribution
        fig.add_trace(go.Histogram(
            x=relevance_scores,
            name="Relevance Scores",
            opacity=0.7,
            nbinsx=20,
            marker_color=self.colors['primary']
        ))
        
        # Add threshold line
        threshold = st.session_state.config.get('weights', {}).get('relevance_threshold', 4.0)
        fig.add_vline(
            x=threshold, 
            line_dash="dash", 
            line_color=self.colors['danger'],
            annotation_text=f"Priority A Threshold ({threshold})"
        )
        
        fig.update_layout(
            title="Paper Score Distribution",
            xaxis_title="Score",
            yaxis_title="Number of Papers",
            showlegend=True,
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_multidimensional_analysis(self, evaluated_papers: List[Dict], top_n: int = 10) -> None:
        """Render multidimensional score analysis"""
        if not evaluated_papers:
            return
        
        # Get top papers για analysis
        top_papers = evaluated_papers[:top_n]
        
        # Prepare data για radar chart
        dimensions = ['relevance', 'novelty', 'tool_value', 'reproducibility', 'impact']
        
        fig = go.Figure()
        
        for i, paper_eval in enumerate(top_papers[:5]):  # Top 5 for readability
            paper = paper_eval['paper']
            scores = paper_eval['overall_scores']
            
            values = [scores[dim] for dim in dimensions]
            
            fig.add_trace(go.Scatterpolar(
                r=values,
                theta=[dim.replace('_', ' ').title() for dim in dimensions],
                fill='toself',
                name=f"{paper.arxiv_id}",
                opacity=0.6
            ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 5]
                )),
            title="Multidimensional Score Analysis (Top 5 Papers)",
            height=500
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_paper_card_advanced(self, paper_eval: Dict, priority_label: str, 
                                  show_details: bool = False) -> None:
        """Render advanced paper card with interactive elements"""
        paper = paper_eval['paper']
        scores = paper_eval['overall_scores']
        
        # Main card container
        with st.container():
            # Header row
            col1, col2, col3 = st.columns([3, 1, 1])
            
            with col1:
                st.markdown(f"""
                **{priority_label}. [{paper.title}](https://arxiv.org/abs/{paper.arxiv_id})**
                """)
                st.caption(f"arXiv:{paper.arxiv_id} | {paper.category} | {paper.authors}")
            
            with col2:
                # Composite score badge
                composite_score = paper_eval.get('composite_score', 0)
                self._render_score_badge("Composite", composite_score, max_score=5.0)
            
            with col3:
                # Relevance score badge  
                relevance_score = paper_eval.get('total_relevance', 0)
                self._render_score_badge("Relevance", relevance_score, max_score=5.0)
            
            # Score breakdown
            if show_details:
                st.markdown("**Score Breakdown:**")
                score_cols = st.columns(5)
                
                score_labels = ['Relevance', 'Novelty', 'Tool Value', 'Reproducibility', 'Impact']
                score_keys = ['relevance', 'novelty', 'tool_value', 'reproducibility', 'impact']
                
                for i, (label, key) in enumerate(zip(score_labels, score_keys)):
                    with score_cols[i]:
                        score_value = scores.get(key, 0)
                        st.metric(label, f"{score_value:.1f}/5.0")
                
                # Filter matches
                filter_matches = [f for f, score in paper_eval.get('filter_scores', {}).items() 
                                if score > 0]
                
                if filter_matches:
                    st.markdown("**Matching Research Areas:**")
                    match_text = " • ".join([f.replace('_', ' ').title() for f in filter_matches])
                    st.write(match_text)
                
                # Abstract preview
                if paper.abstract:
                    with st.expander("📄 Abstract"):
                        st.write(paper.abstract)
                
                # Action buttons
                action_col1, action_col2, action_col3 = st.columns(3)
                
                with action_col1:
                    st.link_button("📖 ArXiv", paper.arxiv_link if paper.arxiv_link else f"https://arxiv.org/abs/{paper.arxiv_id}")
                
                with action_col2:
                    if paper.pdf_link:
                        st.link_button("📄 PDF", paper.pdf_link)
                    else:
                        st.link_button("📄 PDF", f"https://arxiv.org/pdf/{paper.arxiv_id}")
                
                with action_col3:
                    if st.button(f"⭐ Bookmark", key=f"bookmark_{paper.arxiv_id}"):
                        self._bookmark_paper(paper)
            
            st.divider()
    
    def render_filter_configuration_ui(self, current_filters: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """Render user-friendly filter configuration interface"""
        st.subheader("🔬 Configure Research Interests")
        
        updated_filters = {}
        
        # Pre-defined research domains για suggestions
        research_domains = {
            "Uncertainty Quantification": "uncertainty_quantification",
            "Interval Analysis": "interval_analysis", 
            "Surrogate Learning": "surrogate_learning",
            "Materials & CFRP": "materials_cfrp",
            "Multi-Criteria Decision Making": "mcdm",
            "Mathematical Tools": "math_tools"
        }
        
        for display_name, filter_key in research_domains.items():
            with st.expander(f"📋 {display_name}", expanded=False):
                
                # Current keywords
                current_keywords = current_filters.get(filter_key, [])
                keywords_text = ', '.join(current_keywords)
                
                # Text area για editing
                new_keywords_text = st.text_area(
                    f"Keywords for {display_name}",
                    value=keywords_text,
                    height=100,
                    help=f"Enter keywords separated by commas. These will be used to identify relevant papers in {display_name.lower()}.",
                    key=f"filter_edit_{filter_key}"
                )
                
                # Parse keywords
                new_keywords = [k.strip() for k in new_keywords_text.split(',') if k.strip()]
                updated_filters[filter_key] = new_keywords
                
                # Show statistics
                if new_keywords:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Keywords Count", len(new_keywords))
                    with col2:
                        avg_length = sum(len(k) for k in new_keywords) / len(new_keywords)
                        st.metric("Avg Length", f"{avg_length:.1f} chars")
                
                # Quick add suggestions
                if st.button(f"💡 Get Suggestions", key=f"suggest_{filter_key}"):
                    suggestions = self._get_keyword_suggestions(filter_key)
                    if suggestions:
                        st.write("**Suggested keywords:**")
                        suggestion_text = ', '.join(suggestions)
                        st.code(suggestion_text)
        
        return updated_filters
    
    def render_export_options(self, evaluated_papers: List[Dict], config: Dict) -> None:
        """Render comprehensive export options"""
        st.subheader("📥 Export Results")
        
        if not evaluated_papers:
            st.info("No results to export yet")
            return
        
        # Export format selection
        export_format = st.selectbox(
            "Export Format",
            ["CSV", "Markdown Report", "JSON", "PDF Report (Premium)"],
            help="Choose your preferred export format"
        )
        
        # Export scope
        priority_filter = st.selectbox(
            "Papers to Include", 
            ["All Papers", "Priority A Only", "Priority A + B", "Top 20"],
            help="Select which papers to include in export"
        )
        
        # Filter papers based on selection
        filtered_papers = self._filter_papers_for_export(evaluated_papers, priority_filter, config)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Papers to Export", len(filtered_papers))
        
        with col2:
            if st.button("🚀 Generate Export", type="primary"):
                export_data = self._generate_export_data(filtered_papers, export_format, config)
                
                if export_data:
                    filename = f"research_triage_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    
                    if export_format == "CSV":
                        st.download_button(
                            "📊 Download CSV",
                            data=export_data,
                            file_name=f"{filename}.csv",
                            mime="text/csv"
                        )
                    elif export_format == "Markdown Report":
                        st.download_button(
                            "📝 Download Markdown", 
                            data=export_data,
                            file_name=f"{filename}.md",
                            mime="text/markdown"
                        )
                    elif export_format == "JSON":
                        st.download_button(
                            "📋 Download JSON",
                            data=export_data,
                            file_name=f"{filename}.json", 
                            mime="application/json"
                        )
    
    def render_configuration_backup_restore(self, config_manager) -> None:
        """Render configuration backup and restore interface"""
        st.subheader("⚙️ Configuration Management")
        
        tab1, tab2, tab3 = st.tabs(["💾 Backup", "📂 Restore", "👤 Profiles"])
        
        with tab1:
            st.write("**Create Configuration Backup**")
            
            if st.button("Create Backup"):
                current_config = st.session_state.config
                backup_path = config_manager.backup_config(current_config)
                
                if backup_path:
                    st.success(f"✅ Backup created: {backup_path}")
                    
                    # Offer download
                    config_json = config_manager.export_config(current_config)
                    st.download_button(
                        "📥 Download Backup",
                        data=config_json,
                        file_name=f"config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json"
                    )
        
        with tab2:
            st.write("**Restore Configuration**")
            
            uploaded_config = st.file_uploader(
                "Upload Configuration File",
                type=['json'],
                help="Upload a previously exported configuration file"
            )
            
            if uploaded_config:
                config_content = uploaded_config.read().decode('utf-8')
                imported_config = config_manager.import_config(config_content)
                
                if imported_config:
                    st.success("✅ Configuration loaded successfully!")
                    
                    if st.button("Apply Configuration"):
                        st.session_state.config = imported_config
                        st.experimental_rerun()
        
        with tab3:
            st.write("**User Profiles**")
            
            # Create new profile
            with st.expander("Create New Profile"):
                profile_name = st.text_input("Profile Name")
                
                if profile_name and st.button("Create Profile"):
                    success = config_manager.create_user_profile(
                        profile_name,
                        st.session_state.config.get('filters', {}),
                        st.session_state.config
                    )
                    
                    if success:
                        st.success(f"✅ Profile '{profile_name}' created!")
            
            # Load existing profiles
            profiles = config_manager.list_user_profiles()
            
            if profiles:
                selected_profile = st.selectbox("Load Profile", [""] + profiles)
                
                if selected_profile and st.button("Load Profile"):
                    loaded_config = config_manager.load_user_profile(selected_profile)
                    
                    if loaded_config:
                        st.session_state.config = loaded_config
                        st.success(f"✅ Profile '{selected_profile}' loaded!")
                        st.experimental_rerun()
    
    def _render_score_badge(self, label: str, score: float, max_score: float = 5.0) -> None:
        """Render colored score badge"""
        percentage = (score / max_score) * 100
        
        if percentage >= 80:
            color = self.colors['success']
        elif percentage >= 60:
            color = self.colors['info']
        elif percentage >= 40:
            color = self.colors['warning']
        else:
            color = self.colors['danger']
        
        st.markdown(f"""
        <div style="
            background-color: {color};
            color: white;
            padding: 0.3rem 0.6rem;
            border-radius: 0.5rem;
            text-align: center;
            font-weight: bold;
            font-size: 0.8rem;
        ">
            {label}: {score:.1f}
        </div>
        """, unsafe_allow_html=True)
    
    def _calculate_filter_statistics(self, evaluated_papers: List[Dict]) -> Dict[str, Dict]:
        """Calculate statistics για filter effectiveness"""
        filter_stats = {}
        
        for paper_eval in evaluated_papers:
            for filter_name, score in paper_eval.get('filter_scores', {}).items():
                if filter_name not in filter_stats:
                    filter_stats[filter_name] = {
                        'matches': 0,
                        'total_score': 0.0,
                        'scores': []
                    }
                
                if score > 0:
                    filter_stats[filter_name]['matches'] += 1
                    filter_stats[filter_name]['total_score'] += score
                    filter_stats[filter_name]['scores'].append(score)
        
        # Calculate averages
        for filter_name, stats in filter_stats.items():
            if stats['matches'] > 0:
                stats['avg_score'] = stats['total_score'] / stats['matches']
            else:
                stats['avg_score'] = 0.0
        
        return filter_stats
    
    def _get_keyword_suggestions(self, filter_key: str) -> List[str]:
        """Get keyword suggestions για specific filter"""
        suggestions_map = {
            'uncertainty_quantification': [
                'uncertainty propagation', 'error bounds', 'sensitivity analysis',
                'robust statistics', 'confidence bands', 'prediction uncertainty'
            ],
            'surrogate_learning': [
                'metamodel', 'emulator', 'response surface', 'gaussian process',
                'kriging', 'polynomial chaos', 'neural surrogates'
            ],
            'materials_cfrp': [
                'fiber orientation', 'delamination', 'impact damage',
                'thermal expansion', 'stiffness matrix', 'layup design'
            ]
        }
        
        return suggestions_map.get(filter_key, [])
    
    def _filter_papers_for_export(self, evaluated_papers: List[Dict], 
                                priority_filter: str, config: Dict) -> List[Dict]:
        """Filter papers based on export selection"""
        threshold = config.get('weights', {}).get('relevance_threshold', 4.0)
        
        if priority_filter == "Priority A Only":
            return [p for p in evaluated_papers if p['total_relevance'] >= threshold]
        elif priority_filter == "Priority A + B":
            return [p for p in evaluated_papers if p['total_relevance'] >= 3.0]
        elif priority_filter == "Top 20":
            return evaluated_papers[:20]
        else:  # All Papers
            return evaluated_papers
    
    def _generate_export_data(self, papers: List[Dict], export_format: str, config: Dict) -> str:
        """Generate export data in specified format"""
        if export_format == "CSV":
            return self._generate_csv_export(papers)
        elif export_format == "Markdown Report":
            return self.generate_markdown_report(papers, config)
        elif export_format == "JSON":
            return self._generate_json_export(papers)
        else:
            return ""
    
    def _generate_csv_export(self, papers: List[Dict]) -> str:
        """Generate CSV export"""
        data = []
        
        for paper_eval in papers:
            paper = paper_eval['paper']
            scores = paper_eval['overall_scores']
            
            data.append({
                'ArXiv_ID': paper.arxiv_id,
                'Title': paper.title,
                'Authors': paper.authors,
                'Category': paper.category,
                'Relevance_Score': scores.get('relevance', 0),
                'Novelty_Score': scores.get('novelty', 0),
                'Tool_Value': scores.get('tool_value', 0),
                'Reproducibility': scores.get('reproducibility', 0),
                'Impact_Score': scores.get('impact', 0),
                'Composite_Score': paper_eval.get('composite_score', 0),
                'ArXiv_Link': f"https://arxiv.org/abs/{paper.arxiv_id}",
                'PDF_Link': f"https://arxiv.org/pdf/{paper.arxiv_id}"
            })
        
        df = pd.DataFrame(data)
        return df.to_csv(index=False)
    
    def generate_markdown_report(self, papers: List[Dict], config: Dict) -> str:
        """Generate comprehensive markdown report"""
        threshold = config.get('weights', {}).get('relevance_threshold', 4.0)
        
        report = f"""# Research Paper Triage Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Total Papers:** {len(papers)}  
**Priority A Threshold:** {threshold}

## Executive Summary

"""
        
        priority_a = [p for p in papers if p['total_relevance'] >= threshold]
        priority_b = [p for p in papers if 3.0 <= p['total_relevance'] < threshold]
        
        report += f"- **Priority A (Must Read):** {len(priority_a)} papers\n"
        report += f"- **Priority B (Strong Interest):** {len(priority_b)} papers\n\n"
        
        # Priority A section
        if priority_a:
            report += "## 🔥 Priority A - Must Read\n\n"
            
            for i, paper_eval in enumerate(priority_a[:10], 1):
                paper = paper_eval['paper']
                scores = paper_eval['overall_scores']
                
                report += f"### A{i}. {paper.title}\n\n"
                report += f"**ArXiv:** [{paper.arxiv_id}](https://arxiv.org/abs/{paper.arxiv_id})  \n"
                report += f"**Authors:** {paper.authors}  \n"
                report += f"**Category:** {paper.category}  \n\n"
                
                report += "**Scores:**  \n"
                for dim, score in scores.items():
                    report += f"- {dim.replace('_', ' ').title()}: {score:.1f}/5.0  \n"
                
                if paper.abstract:
                    report += f"\n**Abstract:** {paper.abstract[:300]}{'...' if len(paper.abstract) > 300 else ''}\n\n"
                
                report += "---\n\n"
        
        return report
    
    def _generate_json_export(self, papers: List[Dict]) -> str:
        """Generate JSON export"""
        export_data = {
            'generated_at': datetime.now().isoformat(),
            'total_papers': len(papers),
            'papers': []
        }
        
        for paper_eval in papers:
            paper = paper_eval['paper']
            
            paper_data = {
                'arxiv_id': paper.arxiv_id,
                'title': paper.title,
                'authors': paper.authors,
                'category': paper.category,
                'abstract': paper.abstract,
                'scores': paper_eval['overall_scores'],
                'total_relevance': paper_eval['total_relevance'],
                'composite_score': paper_eval.get('composite_score', 0),
                'filter_scores': paper_eval.get('filter_scores', {}),
                'links': {
                    'arxiv': f"https://arxiv.org/abs/{paper.arxiv_id}",
                    'pdf': f"https://arxiv.org/pdf/{paper.arxiv_id}"
                }
            }
            
            export_data['papers'].append(paper_data)
        
        import json
        return json.dumps(export_data, indent=2, ensure_ascii=False)
    
    def _bookmark_paper(self, paper) -> None:
        """Add paper to bookmarks (session state)"""
        if 'bookmarks' not in st.session_state:
            st.session_state.bookmarks = []
        
        bookmark = {
            'arxiv_id': paper.arxiv_id,
            'title': paper.title,
            'bookmarked_at': datetime.now().isoformat()
        }
        
        # Avoid duplicates
        existing_ids = [b['arxiv_id'] for b in st.session_state.bookmarks]
        if paper.arxiv_id not in existing_ids:
            st.session_state.bookmarks.append(bookmark)
            st.success(f"📑 Bookmarked: {paper.title[:50]}...")

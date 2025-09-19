#!/usr/bin/env python3
"""
Configuration Manager Module  
Handles user research preferences, filter management, and settings persistence
"""

import json
import os
from typing import Dict, List, Any, Optional
from pathlib import Path
import streamlit as st
from datetime import datetime
import copy

class ConfigManager:
    """
    Manages user configuration για research interests, scoring weights, και preferences
    """
    
    def __init__(self, config_dir: str = "configs"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        self.default_config_file = self.config_dir / "default_config.json"
        self.user_configs_dir = self.config_dir / "user_configs"
        self.user_configs_dir.mkdir(exist_ok=True)
        
    def get_default_config(self) -> Dict[str, Any]:
        """Returns default research configuration"""
        default_config = {
            "version": "1.0",
            "created_at": datetime.now().isoformat(),
            "filters": {
                "global_optimization": [
                    "global optimization", "branch and bound", "branch and prune", 
                    "interval arithmetic", "evolutionary algorithm", "genetic algorithm",
                    "trust region", "quasi newton", "bfgs", "optimization method",
                    "mathematical programming", "nonlinear optimization"
                ],
                "uncertainty_quantification": [
                    "uncertainty quantification", "interval analysis", "prediction interval",
                    "uncertainty propagation", "interval arithmetic", "robust analysis", 
                    "probabilistic analysis", "monte carlo", "bayesian", "reliability",
                    "error analysis", "sensitivity analysis"
                ],
                "neural_network_training": [
                    "neural network training", "backpropagation", "bfgs", "quasi newton",
                    "conjugate gradient", "spectral method", "neural network optimization",
                    "training algorithm", "gradient descent", "network learning"
                ],
                "composite_materials": [
                    "composite materials", "unidirectional composite", "mechanical properties",
                    "failure analysis", "aircraft component", "fuselage panel", 
                    "sustainability assessment", "carbon fiber", "material characterization",
                    "structural analysis", "digital twin", "fiber bragg grating"
                ],
                "numerical_methods": [
                    "numerical analysis", "numerical methods", "computational methods",
                    "polynomial systems", "nonlinear equations", "scientific computing",
                    "interval methods", "validated numerics", "iterative methods"
                ],
                "mcdm": [
                    "multi criteria decision making", "MCDM", "MCDA","decision analysis", 
                    "ranking methods", "sustainability metrics", "AHP", "TOPSIS",
                    "performance evaluation", "algorithm comparison", "metaheuristic evaluation"
                ]
            },
            "weights": {
                "title_weight": 3.0,
                "abstract_weight": 1.0,
                "category_weight": 0.5,
                "relevance_threshold": 3.0,  
                "novelty_baseline": 2.0,
                "tool_baseline": 2.0,
                "reproducibility_baseline": 2.0
            },
            "display_preferences": {
                "max_priority_a": 6,
                "max_priority_b": 10,
                "show_scores": True,
                "show_abstracts": True,
                "compact_view": False
            },
            "search_preferences": {
                "default_sources": ["ArXiv"],  # Only ArXiv για να αποφύγουμε Scholar rate limiting
                "default_max_results": 20,     # Μειώνω για faster searches
                "default_date_filter": "Last 3 months",
                "enable_auto_enrichment": True
            }
        }
        
        return default_config
    
    def save_config(self, config: Dict[str, Any], filename: str = "current_config.json") -> bool:
        """Save configuration to file"""
        try:
            config_path = self.config_dir / filename
            config_copy = copy.deepcopy(config)
            config_copy["last_modified"] = datetime.now().isoformat()
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config_copy, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            st.error(f"Error saving configuration: {e}")
            return False
    
    def load_config(self, filename: str = "current_config.json") -> Optional[Dict[str, Any]]:
        """Load configuration from file"""
        try:
            config_path = self.config_dir / filename
            
            if not config_path.exists():
                return self.get_default_config()
            
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Validate and merge with defaults if needed
            return self._validate_and_merge_config(config)
            
        except Exception as e:
            st.error(f"Error loading configuration: {e}")
            return self.get_default_config()
    
    def _validate_and_merge_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate loaded config and merge with defaults για missing fields"""
        default_config = self.get_default_config()
        
        # Merge with defaults
        merged_config = copy.deepcopy(default_config)
        
        for section, values in config.items():
            if section in merged_config:
                if isinstance(values, dict):
                    merged_config[section].update(values)
                else:
                    merged_config[section] = values
        
        return merged_config
    
    def create_user_profile(self, profile_name: str, research_areas: Dict[str, List[str]], 
                          preferences: Dict[str, Any] = None) -> bool:
        """Create named user profile"""
        try:
            profile = {
                "profile_name": profile_name,
                "created_at": datetime.now().isoformat(),
                "filters": research_areas,
                "weights": preferences.get("weights", {}) if preferences else {},
                "display_preferences": preferences.get("display", {}) if preferences else {},
                "search_preferences": preferences.get("search", {}) if preferences else {}
            }
            
            # Merge with defaults
            default_config = self.get_default_config()
            for section in ["weights", "display_preferences", "search_preferences"]:
                if not profile[section]:
                    profile[section] = default_config[section]
                else:
                    merged_section = copy.deepcopy(default_config[section])
                    merged_section.update(profile[section])
                    profile[section] = merged_section
            
            profile_path = self.user_configs_dir / f"{profile_name.replace(' ', '_').lower()}.json"
            
            with open(profile_path, 'w', encoding='utf-8') as f:
                json.dump(profile, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            st.error(f"Error creating user profile: {e}")
            return False
    
    def list_user_profiles(self) -> List[str]:
        """List available user profiles"""
        try:
            profiles = []
            for profile_file in self.user_configs_dir.glob("*.json"):
                profile_name = profile_file.stem.replace('_', ' ').title()
                profiles.append(profile_name)
            return sorted(profiles)
        except Exception as e:
            st.error(f"Error listing profiles: {e}")
            return []
    
    def load_user_profile(self, profile_name: str) -> Optional[Dict[str, Any]]:
        """Load specific user profile"""
        try:
            profile_filename = f"{profile_name.replace(' ', '_').lower()}.json"
            profile_path = self.user_configs_dir / profile_filename
            
            if not profile_path.exists():
                return None
            
            with open(profile_path, 'r', encoding='utf-8') as f:
                profile = json.load(f)
            
            # Convert to standard config format
            config = {
                "version": "1.0",
                "profile_name": profile.get("profile_name", profile_name),
                "filters": profile.get("filters", {}),
                "weights": profile.get("weights", {}),
                "display_preferences": profile.get("display_preferences", {}),
                "search_preferences": profile.get("search_preferences", {})
            }
            
            return self._validate_and_merge_config(config)
            
        except Exception as e:
            st.error(f"Error loading profile '{profile_name}': {e}")
            return None
    
    def delete_user_profile(self, profile_name: str) -> bool:
        """Delete user profile"""
        try:
            profile_filename = f"{profile_name.replace(' ', '_').lower()}.json"
            profile_path = self.user_configs_dir / profile_filename
            
            if profile_path.exists():
                profile_path.unlink()
                return True
            return False
            
        except Exception as e:
            st.error(f"Error deleting profile '{profile_name}': {e}")
            return False
    
    def export_config(self, config: Dict[str, Any]) -> str:
        """Export configuration as JSON string"""
        try:
            return json.dumps(config, indent=2, ensure_ascii=False)
        except Exception as e:
            st.error(f"Error exporting configuration: {e}")
            return ""
    
    def import_config(self, config_json: str) -> Optional[Dict[str, Any]]:
        """Import configuration from JSON string"""
        try:
            config = json.loads(config_json)
            return self._validate_and_merge_config(config)
        except json.JSONDecodeError as e:
            st.error(f"Invalid JSON format: {e}")
            return None
        except Exception as e:
            st.error(f"Error importing configuration: {e}")
            return None
    
    def get_filter_suggestions(self, research_domain: str) -> List[str]:
        """Get keyword suggestions για specific research domain"""
        suggestions = {
            "machine_learning": [
                "deep learning", "neural networks", "gradient descent", "backpropagation",
                "convolutional", "transformer", "attention", "reinforcement learning"
            ],
            "uncertainty_quantification": [
                "bayesian", "gaussian process", "variational inference", "mcmc",
                "bootstrap", "confidence interval", "prediction interval", "credible interval"
            ],
            "optimization": [
                "convex optimization", "non-convex", "gradient descent", "adam", "sgd",
                "constrained optimization", "lagrange", "karush-kuhn-tucker"
            ],
            "numerical_methods": [
                "finite element", "finite difference", "spectral method", "multigrid",
                "iterative solver", "preconditioning", "numerical stability"
            ],
            "materials_science": [
                "mechanical properties", "composite materials", "microstructure",
                "phase transformation", "crystal structure", "defect modeling"
            ],
            "signal_processing": [
                "fourier transform", "wavelet", "signal denoising", "compression",
                "time-frequency analysis", "digital filter"
            ]
        }
        
        return suggestions.get(research_domain.lower(), [])
    
    def analyze_filter_effectiveness(self, evaluated_papers: List[Dict]) -> Dict[str, Any]:
        """Analyze how well current filters are working"""
        if not evaluated_papers:
            return {}
        
        filter_stats = {}
        
        for paper_eval in evaluated_papers:
            for filter_name, score in paper_eval.get('filter_scores', {}).items():
                if filter_name not in filter_stats:
                    filter_stats[filter_name] = {
                        'total_matches': 0,
                        'total_score': 0.0,
                        'high_scores': 0,  # score >= 3.0
                        'papers': []
                    }
                
                if score > 0:
                    filter_stats[filter_name]['total_matches'] += 1
                    filter_stats[filter_name]['total_score'] += score
                    filter_stats[filter_name]['papers'].append({
                        'arxiv_id': paper_eval['paper'].arxiv_id,
                        'title': paper_eval['paper'].title,
                        'score': score
                    })
                    
                    if score >= 3.0:
                        filter_stats[filter_name]['high_scores'] += 1
        
        # Calculate effectiveness metrics
        analysis = {}
        for filter_name, stats in filter_stats.items():
            if stats['total_matches'] > 0:
                analysis[filter_name] = {
                    'match_count': stats['total_matches'],
                    'average_score': stats['total_score'] / stats['total_matches'],
                    'high_score_ratio': stats['high_scores'] / stats['total_matches'],
                    'effectiveness_rating': self._calculate_effectiveness_rating(stats),
                    'top_papers': sorted(stats['papers'], key=lambda x: x['score'], reverse=True)[:3]
                }
        
        return analysis
    
    def _calculate_effectiveness_rating(self, stats: Dict) -> str:
        """Calculate effectiveness rating για filter"""
        if stats['total_matches'] == 0:
            return "No matches"
        
        avg_score = stats['total_score'] / stats['total_matches']
        high_score_ratio = stats['high_scores'] / stats['total_matches']
        
        if avg_score >= 3.0 and high_score_ratio >= 0.5:
            return "Excellent"
        elif avg_score >= 2.0 and high_score_ratio >= 0.3:
            return "Good"
        elif avg_score >= 1.0:
            return "Fair"
        else:
            return "Poor"
    
    def suggest_filter_improvements(self, analysis: Dict[str, Any]) -> List[str]:
        """Suggest improvements based on filter analysis"""
        suggestions = []
        
        for filter_name, stats in analysis.items():
            rating = stats.get('effectiveness_rating', 'Unknown')
            
            if rating == "Poor":
                suggestions.append(f"Consider adding more specific keywords to '{filter_name}' or broaden the scope")
            elif rating == "Fair":
                suggestions.append(f"'{filter_name}' shows moderate performance - try adding synonyms and related terms")
            elif stats['match_count'] < 3:
                suggestions.append(f"'{filter_name}' has few matches - consider expanding keyword list")
        
        if not suggestions:
            suggestions.append("Your filters are performing well! Consider fine-tuning weights for better prioritization.")
        
        return suggestions
    
    def backup_config(self, config: Dict[str, Any]) -> str:
        """Create backup of current configuration"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"config_backup_{timestamp}.json"
            backup_path = self.config_dir / "backups"
            backup_path.mkdir(exist_ok=True)
            
            full_backup_path = backup_path / backup_filename
            
            with open(full_backup_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            return str(full_backup_path)
            
        except Exception as e:
            st.error(f"Error creating backup: {e}")
            return ""

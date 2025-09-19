#!/usr/bin/env python3
"""
Utility Functions Module
Helper functions για data processing, validation, and common operations
"""

import re
import string
import unicodedata
from typing import List, Dict, Any, Optional, Tuple
import hashlib
import logging
from datetime import datetime, timedelta
import requests
from urllib.parse import urlparse, quote
import time
import streamlit as st

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TextProcessor:
    """Text processing utilities για paper content analysis"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text content"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove non-printable characters
        text = ''.join(char for char in text if char.isprintable() or char.isspace())
        
        # Normalize unicode
        text = unicodedata.normalize('NFKD', text)
        
        return text.strip()
    
    @staticmethod
    def extract_keywords(text: str, min_length: int = 3, max_length: int = 50) -> List[str]:
        """Extract meaningful keywords από text"""
        if not text:
            return []
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove punctuation except hyphens
        text = re.sub(r'[^\w\s\-]', ' ', text)
        
        # Split into words
        words = text.split()
        
        # Filter words
        keywords = []
        stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'must', 'this', 'that', 'these', 'those', 'a', 'an'}
        
        for word in words:
            word = word.strip('-')
            if (min_length <= len(word) <= max_length and 
                word not in stop_words and
                not word.isdigit() and
                re.match(r'^[a-zA-Z\-]+$', word)):
                keywords.append(word)
        
        return list(set(keywords))
    
    @staticmethod
    def calculate_text_similarity(text1: str, text2: str) -> float:
        """Calculate similarity between two texts using Jaccard similarity"""
        if not text1 or not text2:
            return 0.0
        
        # Get word sets
        words1 = set(TextProcessor.extract_keywords(text1))
        words2 = set(TextProcessor.extract_keywords(text2))
        
        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def extract_technical_terms(text: str) -> List[str]:
        """Extract technical terms και acronyms από text"""
        if not text:
            return []
        
        technical_terms = []
        
        # Find acronyms (2-6 uppercase letters)
        acronyms = re.findall(r'\b[A-Z]{2,6}\b', text)
        technical_terms.extend(acronyms)
        
        # Find technical patterns
        patterns = [
            r'\b\w+[-_]\w+\b',  # Hyphenated/underscored terms
            r'\b[A-Z][a-z]+[A-Z][a-zA-Z]*\b',  # CamelCase
            r'\b\w*(?:algorithm|method|approach|technique|framework|model|system)\b'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            technical_terms.extend(matches)
        
        return list(set(technical_terms))

class ArxivUtils:
    """Utilities για ArXiv ID validation and URL handling"""
    
    @staticmethod
    def validate_arxiv_id(arxiv_id: str) -> bool:
        """Validate ArXiv ID format"""
        if not arxiv_id:
            return False
        
        # New format: YYMM.NNNN[vN]  
        new_format = r'^\d{4}\.\d{4,5}(v\d+)?$'
        
        # Old format: subject-class/YYMMnnn[vN]
        old_format = r'^[a-z-]+(.[A-Z]{2})?\/\d{7}(v\d+)?$'
        
        return bool(re.match(new_format, arxiv_id) or re.match(old_format, arxiv_id))
    
    @staticmethod
    def extract_arxiv_id_from_url(url: str) -> Optional[str]:
        """Extract ArXiv ID από URL"""
        if not url:
            return None
        
        # Common ArXiv URL patterns
        patterns = [
            r'arxiv\.org\/abs\/([^\/\?]+)',
            r'arxiv\.org\/pdf\/([^\/\?\.]+)',
            r'arxiv\.org\/format\/([^\/\?]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                arxiv_id = match.group(1)
                # Remove version if present για canonical ID
                canonical_id = re.sub(r'v\d+$', '', arxiv_id)
                return canonical_id
        
        return None
    
    @staticmethod
    def generate_arxiv_urls(arxiv_id: str) -> Dict[str, str]:
        """Generate standard ArXiv URLs για given ID"""
        if not ArxivUtils.validate_arxiv_id(arxiv_id):
            return {}
        
        base_id = re.sub(r'v\d+$', '', arxiv_id)  # Remove version
        
        return {
            'abstract': f"https://arxiv.org/abs/{base_id}",
            'pdf': f"https://arxiv.org/pdf/{base_id}.pdf",
            'source': f"https://arxiv.org/e-print/{base_id}",
            'bibtex': f"https://arxiv.org/bibtex/{base_id}"
        }
    
    @staticmethod
    def parse_arxiv_category(category: str) -> Dict[str, str]:
        """Parse ArXiv category into subject area and subcategory"""
        if not category:
            return {'subject': '', 'subcategory': ''}
        
        # Subject area mappings
        subject_areas = {
            'cs': 'Computer Science',
            'math': 'Mathematics', 
            'physics': 'Physics',
            'stat': 'Statistics',
            'econ': 'Economics',
            'eess': 'Electrical Engineering and Systems Science',
            'q-bio': 'Quantitative Biology',
            'q-fin': 'Quantitative Finance',
            'cond-mat': 'Condensed Matter',
            'astro-ph': 'Astrophysics',
            'hep-ex': 'High Energy Physics - Experiment',
            'hep-lat': 'High Energy Physics - Lattice',
            'hep-ph': 'High Energy Physics - Phenomenology',
            'hep-th': 'High Energy Physics - Theory',
            'gr-qc': 'General Relativity and Quantum Cosmology',
            'math-ph': 'Mathematical Physics',
            'nlin': 'Nonlinear Sciences',
            'nucl-ex': 'Nuclear Experiment',
            'nucl-th': 'Nuclear Theory',
            'quant-ph': 'Quantum Physics'
        }
        
        # Split category
        parts = category.split('.')
        if len(parts) >= 1:
            subject_key = parts[0]
            subject = subject_areas.get(subject_key, subject_key.upper())
            subcategory = parts[1] if len(parts) > 1 else ''
            
            return {
                'subject': subject,
                'subcategory': subcategory,
                'full_category': category
            }
        
        return {'subject': category, 'subcategory': '', 'full_category': category}

class DataValidator:
    """Data validation utilities"""
    
    @staticmethod
    def validate_paper_data(paper) -> Tuple[bool, List[str]]:
        """Validate paper data completeness and quality"""
        errors = []
        
        # Required fields
        if not hasattr(paper, 'arxiv_id') or not paper.arxiv_id:
            errors.append("Missing ArXiv ID")
        elif not ArxivUtils.validate_arxiv_id(paper.arxiv_id):
            errors.append("Invalid ArXiv ID format")
        
        if not hasattr(paper, 'title') or not paper.title or len(paper.title.strip()) < 10:
            errors.append("Missing or too short title")
        
        if not hasattr(paper, 'abstract') or not paper.abstract or len(paper.abstract.strip()) < 50:
            errors.append("Missing or too short abstract")
        
        # Optional but recommended fields
        if not hasattr(paper, 'authors') or not paper.authors:
            errors.append("Missing authors (warning)")
        
        if not hasattr(paper, 'category') or not paper.category:
            errors.append("Missing category (warning)")
        
        # Content quality checks
        if hasattr(paper, 'title') and paper.title:
            if len(paper.title) > 300:
                errors.append("Title unusually long")
            
            if not re.search(r'[a-zA-Z]', paper.title):
                errors.append("Title contains no letters")
        
        if hasattr(paper, 'abstract') and paper.abstract:
            if len(paper.abstract) > 5000:
                errors.append("Abstract unusually long")
            
            if len(paper.abstract) < 100:
                errors.append("Abstract unusually short")
        
        is_valid = len([e for e in errors if not e.endswith("(warning)")]) == 0
        
        return is_valid, errors
    
    @staticmethod
    def validate_configuration(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate configuration completeness"""
        errors = []
        
        # Check required sections
        required_sections = ['filters', 'weights']
        for section in required_sections:
            if section not in config:
                errors.append(f"Missing required section: {section}")
        
        # Validate filters
        if 'filters' in config:
            if not isinstance(config['filters'], dict):
                errors.append("Filters must be a dictionary")
            else:
                for filter_name, keywords in config['filters'].items():
                    if not isinstance(keywords, list):
                        errors.append(f"Keywords for {filter_name} must be a list")
                    elif len(keywords) == 0:
                        errors.append(f"No keywords defined for {filter_name}")
        
        # Validate weights
        if 'weights' in config:
            weights = config['weights']
            
            numeric_weights = ['title_weight', 'abstract_weight', 'category_weight', 'relevance_threshold']
            for weight_name in numeric_weights:
                if weight_name not in weights:
                    errors.append(f"Missing weight: {weight_name}")
                elif not isinstance(weights[weight_name], (int, float)):
                    errors.append(f"{weight_name} must be numeric")
                elif weights[weight_name] < 0:
                    errors.append(f"{weight_name} must be non-negative")
        
        is_valid = len(errors) == 0
        return is_valid, errors

class CacheManager:
    """Simple caching utilities για expensive operations"""
    
    def __init__(self, max_size: int = 100):
        self.cache = {}
        self.max_size = max_size
        self.access_times = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get item από cache"""
        if key in self.cache:
            self.access_times[key] = time.time()
            return self.cache[key]
        return None
    
    def set(self, key: str, value: Any) -> None:
        """Set item στο cache"""
        # Clean up if at max size
        if len(self.cache) >= self.max_size:
            self._evict_oldest()
        
        self.cache[key] = value
        self.access_times[key] = time.time()
    
    def _evict_oldest(self) -> None:
        """Remove least recently used item"""
        if not self.access_times:
            return
        
        oldest_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])
        del self.cache[oldest_key]
        del self.access_times[oldest_key]
    
    def clear(self) -> None:
        """Clear all cached items"""
        self.cache.clear()
        self.access_times.clear()

class SessionManager:
    """Streamlit session state management utilities"""
    
    @staticmethod
    def initialize_session_state() -> None:
        """Initialize default session state variables"""
        defaults = {
            'papers': [],
            'scored_papers': [],
            'config': {},
            'bookmarks': [],
            'analysis_cache': {},
            'last_analysis_time': None,
            'processing_status': 'idle'
        }
        
        for key, default_value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default_value
    
    @staticmethod
    def clear_analysis_data() -> None:
        """Clear analysis-related session data"""
        keys_to_clear = ['scored_papers', 'analysis_cache', 'last_analysis_time']
        
        for key in keys_to_clear:
            if key in st.session_state:
                if isinstance(st.session_state[key], list):
                    st.session_state[key] = []
                elif isinstance(st.session_state[key], dict):
                    st.session_state[key] = {}
                else:
                    st.session_state[key] = None
    
    @staticmethod
    def get_session_stats() -> Dict[str, Any]:
        """Get statistics about current session"""
        stats = {
            'papers_loaded': len(st.session_state.get('papers', [])),
            'papers_analyzed': len(st.session_state.get('scored_papers', [])),
            'bookmarks_count': len(st.session_state.get('bookmarks', [])),
            'config_loaded': bool(st.session_state.get('config', {})),
            'last_analysis': st.session_state.get('last_analysis_time'),
            'processing_status': st.session_state.get('processing_status', 'idle')
        }
        
        return stats

class PerformanceMonitor:
    """Performance monitoring utilities"""
    
    def __init__(self):
        self.start_times = {}
        self.measurements = {}
    
    def start_timer(self, operation: str) -> None:
        """Start timing an operation"""
        self.start_times[operation] = time.time()
    
    def end_timer(self, operation: str) -> float:
        """End timing and record duration"""
        if operation not in self.start_times:
            return 0.0
        
        duration = time.time() - self.start_times[operation]
        
        if operation not in self.measurements:
            self.measurements[operation] = []
        
        self.measurements[operation].append(duration)
        del self.start_times[operation]
        
        return duration
    
    def get_stats(self, operation: str) -> Dict[str, float]:
        """Get performance statistics για operation"""
        if operation not in self.measurements or not self.measurements[operation]:
            return {}
        
        durations = self.measurements[operation]
        
        return {
            'count': len(durations),
            'total': sum(durations),
            'average': sum(durations) / len(durations),
            'min': min(durations),
            'max': max(durations),
            'latest': durations[-1]
        }
    
    def clear_measurements(self) -> None:
        """Clear all performance measurements"""
        self.measurements.clear()
        self.start_times.clear()

class ErrorHandler:
    """Error handling and logging utilities"""
    
    @staticmethod
    def log_error(error: Exception, context: str = "", user_facing: bool = True) -> None:
        """Log error with context information"""
        error_msg = f"Error in {context}: {str(error)}"
        logger.error(error_msg, exc_info=True)
        
        if user_facing:
            st.error(f"An error occurred: {str(error)}")
    
    @staticmethod
    def safe_execute(func, default_return=None, context: str = ""):
        """Safely execute function with error handling"""
        try:
            return func()
        except Exception as e:
            ErrorHandler.log_error(e, context)
            return default_return
    
    @staticmethod
    def validate_and_execute(func, validation_func, error_message: str = "Validation failed"):
        """Execute function only after validation passes"""
        try:
            if validation_func():
                return func()
            else:
                st.error(error_message)
                return None
        except Exception as e:
            ErrorHandler.log_error(e, "validate_and_execute")
            return None

# Global instances
cache_manager = CacheManager()
performance_monitor = PerformanceMonitor()

# Utility functions
def hash_string(text: str) -> str:
    """Generate hash για text content"""
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def format_time_ago(timestamp: datetime) -> str:
    """Format timestamp as 'time ago' string"""
    now = datetime.now()
    diff = now - timestamp
    
    if diff.days > 0:
        return f"{diff.days} day{'s' if diff.days != 1 else ''} ago"
    elif diff.seconds > 3600:
        hours = diff.seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif diff.seconds > 60:
        minutes = diff.seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    else:
        return "Just now"

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to maximum length"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def format_number(num: float, precision: int = 2) -> str:
    """Format number with appropriate precision"""
    if num == 0:
        return "0"
    elif abs(num) >= 1000:
        return f"{num:,.{precision}f}"
    elif abs(num) >= 1:
        return f"{num:.{precision}f}"
    else:
        return f"{num:.{precision+2}f}"

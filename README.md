# Research Paper Triage System

**A multiobjective AI-powered paper recommendation engine for academic research**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Overview

The Research Paper Triage System is a sophisticated academic tool designed to help researchers efficiently prioritize and evaluate large volumes of scientific papers. Developed at the University of Peloponnese, Department of Electrical and Computer Engineering, this system employs multiobjective optimization techniques to automatically score and rank papers across five key dimensions.

### Key Features

- **Automated Paper Extraction**: Parse daily IArxiv email feeds and extract paper metadata
- **Online Search Integration**: Search ArXiv and Google Scholar with advanced filtering
- **Multiobjective Scoring**: Evaluate papers across 5 dimensions (Relevance, Novelty, Tool Value, Reproducibility, Impact)
- **Intelligent Prioritization**: Automatic classification into Priority A/B/C categories
- **Configurable Research Filters**: Customize keyword sets for specific research domains
- **Professional UI**: Clean, academic interface with university branding
- **Export Capabilities**: Generate reports in CSV, JSON, and Markdown formats
- **Research Analytics**: Visualizations and insights for paper collections

## Academic Context

This system addresses the growing challenge of information overload in academic research. With thousands of papers published daily, researchers need intelligent tools to identify the most relevant work in their field. The multiobjective approach considers not just topical relevance, but also practical utility, methodological rigor, and potential impact.

### Supported Research Domains

The system comes pre-configured with filters for:
- Global Optimization
- Uncertainty Quantification  
- Neural Network Training
- Composite Materials
- Numerical Methods
- Multi-Criteria Decision Making (MCDM)

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/research-paper-triage.git
   cd research-paper-triage
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   streamlit run app.py
   ```

4. **Access the interface:**
   Open your browser to `http://localhost:8501` or online at `https://ece-research-triage.streamlit.app/`

### Docker Deployment (Optional)

```bash
docker build -t research-triage .
docker run -p 8501:8501 research-triage
```

## Usage

### Paper Input Methods

#### 1. Email Upload
- Export your daily IArxiv email as a `.eml` file
- Upload through the "Upload Email" tab
- System automatically extracts paper metadata

#### 2. Online Search
- Use the "Online Search" tab
- Enter research keywords
- Select sources (ArXiv, Google Scholar)
- Configure date range and result limits

### Configuration

#### Research Interests
Navigate to the sidebar to configure your research filters:

```python
# Example filter configuration
filters = {
    "uncertainty_quantification": [
        "uncertainty quantification", "interval analysis", "monte carlo",
        "bayesian", "robust analysis", "prediction interval"
    ],
    "optimization": [
        "global optimization", "evolutionary algorithm", "branch and bound",
        "quasi newton", "trust region", "mathematical programming"
    ]
}
```

#### Scoring Parameters
Adjust scoring weights to match your priorities:
- **Title Weight**: Importance of keywords in paper titles (default: 3.0)
- **Abstract Weight**: Importance of keywords in abstracts (default: 1.0)
- **Category Weight**: Importance of ArXiv category matches (default: 0.5)
- **Priority A Threshold**: Minimum score for Priority A classification (default: 4.0)

### Analysis Workflow

1. **Input Papers**: Upload email or search online sources
2. **Run Analysis**: Click "Run Multiobjective Analysis"
3. **Review Results**: Examine prioritized paper lists and visualizations
4. **Export Results**: Download reports in preferred format

## Technical Architecture

### Core Components

- **`app.py`**: Main Streamlit application and UI
- **`paper_extractor.py`**: Email parsing and online search functionality
- **`scoring_engine.py`**: Multiobjective scoring algorithm implementation
- **`config_manager.py`**: Configuration and user preference management
- **`gui_components.py`**: Professional UI components and visualizations
- **`utils.py`**: Utility functions for text processing and data validation

### Scoring Algorithm

The system evaluates papers across five dimensions:

1. **Relevance** (30%): Domain-specific keyword matching with weighted contributions
2. **Impact** (25%): Estimated contribution potential based on relevance and tool value
3. **Tool Value** (20%): Practical implementation and methodological utility
4. **Novelty** (15%): Innovation indicators and novel contribution assessment
5. **Reproducibility** (10%): Code availability and methodological transparency

### Dependencies

Core dependencies include:
- `streamlit`: Web application framework
- `pandas`: Data manipulation and analysis
- `plotly`: Interactive visualizations
- `requests`: HTTP client for API calls
- `beautifulsoup4`: HTML parsing for email extraction
- `feedparser`: RSS/Atom feed parsing for ArXiv
- `scikit-learn`: Machine learning utilities
- `numpy`: Numerical computing

## Configuration Files

### Research Filters
Customize research areas in the sidebar or by editing configuration files:

```json
{
  "filters": {
    "your_research_area": [
      "keyword1", "keyword2", "phrase with spaces"
    ]
  },
  "weights": {
    "title_weight": 3.0,
    "abstract_weight": 1.0,
    "relevance_threshold": 4.0
  }
}
```

### Export Formats

The system supports multiple export formats:

- **CSV**: Tabular data for spreadsheet analysis
- **JSON**: Structured data for programmatic processing  
- **Markdown**: Human-readable reports with formatting

## Contributing

We welcome contributions to improve the Research Paper Triage System. Please follow these guidelines:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/your-feature`
3. **Commit changes**: `git commit -am 'Add your feature'`
4. **Push to branch**: `git push origin feature/your-feature`
5. **Submit pull request**

### Development Setup

```bash
pip install -r requirements-dev.txt
python -m pytest tests/
black .
flake8 .
```

## Performance Considerations

- **Large Paper Sets**: For >1000 papers, consider batch processing
- **Online Search Limits**: Respect rate limits for ArXiv and Google Scholar APIs
- **Memory Usage**: Monitor memory usage with large abstract collections
- **Export Size**: Large datasets may require chunked exports

## Troubleshooting

### Common Issues

**Import Errors**: The system includes fallback modes for missing dependencies
```bash
pip install --upgrade -r requirements.txt
```

**Memory Issues**: Reduce batch size or enable pagination for large datasets

**Search Failures**: Check internet connection and API rate limits

**Export Problems**: Verify file permissions and available disk space

### Debug Mode

Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Academic Citations

If you use this system in your research, please cite:

```bibtex
@software{research_paper_triage,
  title={Research Paper Triage System: Multiobjective AI-Powered Paper Recommendation},
  author={Sotiropoulos, Dimitris},
  year={2025},
  institution={University of Peloponnese, Department of Electrical and Computer Engineering},
  url={https://github.com/your-username/research-paper-triage}
}
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contact

**Prof. Dimitris Sotiropoulos**  
Associate Professor  
Department of Electrical and Computer Engineering  
School of Engineering  
University of Peloponnese  

Email: dg.sotiropoulos@go.uop.gr

## Acknowledgments

- University of Peloponnese for institutional support
- ArXiv for providing open access to scientific papers
- Streamlit community for the excellent web framework
- Contributors and beta testers

## Roadmap

### Upcoming Features

- **Enhanced ML Models**: Deep learning-based relevance scoring
- **Citation Analysis**: Integration with citation networks
- **Collaborative Filtering**: Multi-user recommendation system
- **Mobile Interface**: Responsive design for mobile access
- **API Access**: RESTful API for programmatic access
- **Advanced Analytics**: Trend analysis and research gap identification

### Version History

- **v1.0.0**: Initial release with core functionality
- **v1.1.0**: Enhanced export features and UI improvements
- **v1.2.0**: Advanced filtering and configuration options

---

**Note**: This system is designed for academic research purposes. Please respect the terms of service of external APIs and data sources.

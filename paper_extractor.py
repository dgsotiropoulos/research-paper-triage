#!/usr/bin/env python3
"""
Paper Extractor Module
Handles email parsing and online paper searches from arXiv and Google Scholar
"""

import re
import time
import json
from dataclasses import dataclass
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import urllib.parse

# Optional imports με graceful fallbacks
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    print("⚠️  requests not available - online search disabled")

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False
    print("⚠️  beautifulsoup4 not available - HTML email parsing will use regex fallback")

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False
    print("⚠️  feedparser not available - ArXiv RSS parsing disabled")

try:
    import scholarly
    HAS_SCHOLARLY = True
except ImportError:
    HAS_SCHOLARLY = False
    print("⚠️  scholarly not available - Google Scholar search disabled")

@dataclass
class Paper:
    """Data class για αποθήκευση paper information"""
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
    source: str = "email"  # email, arxiv, scholar

class PaperExtractor:
    """Κεντρική κλάση για εξαγωγή papers από διάφορες πηγές"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def extract_from_email(self, email_content: str) -> List[Paper]:
        """Εξάγει papers από IArxiv email content"""
        try:
            # Detect if it's HTML email
            if '<html' in email_content.lower() or '<body' in email_content.lower():
                return self._extract_from_html_email(email_content)
            else:
                return self._extract_from_text_email(email_content)
        except Exception as e:
            print(f"Error extracting from email: {e}")
            return []
    
    def _extract_from_html_email(self, html_content: str) -> List[Paper]:
        """Εξαγωγή από HTML email format με fallback regex parsing"""
        if HAS_BS4:
            return self._extract_with_beautifulsoup(html_content)
        else:
            return self._extract_with_regex_fallback(html_content)
    
    def _extract_with_beautifulsoup(self, html_content: str) -> List[Paper]:
        """Extract using BeautifulSoup (preferred method)"""
        soup = BeautifulSoup(html_content, 'html.parser')
        papers = []
        
        # Find all paper blocks - same logic as original
        paper_blocks = soup.find_all('td', style=lambda x: x and 'text-align: left; padding: 25px 15px 30px;' in x)
        
        for block in paper_blocks:
            try:
                paper = self._parse_html_paper_block(block)
                if paper and paper.arxiv_id:
                    papers.append(paper)
            except Exception as e:
                print(f"Error parsing paper block: {e}")
                continue
        
        return papers
    
    def _extract_with_regex_fallback(self, html_content: str) -> List[Paper]:
        """Fallback regex-based HTML parsing (when BeautifulSoup not available)"""
        papers = []
        print("📝 Using regex fallback για HTML parsing...")
        
        try:
            # Look για arXiv ID patterns στο HTML
            arxiv_pattern = r'(\d{4}\.\d{5})'
            arxiv_matches = re.findall(arxiv_pattern, html_content)
            
            for arxiv_id in arxiv_matches[:20]:  # Limit to first 20
                try:
                    # Try to extract paper info around each arXiv ID
                    paper = self._extract_paper_from_html_regex(html_content, arxiv_id)
                    if paper:
                        papers.append(paper)
                except Exception as e:
                    print(f"Error extracting paper {arxiv_id}: {e}")
                    continue
            
            print(f"📄 Extracted {len(papers)} papers using regex fallback")
            
        except Exception as e:
            print(f"Regex fallback failed: {e}")
            # Last resort - return mock papers για demo
            papers = self._create_demo_papers()
        
        return papers
    
    def _extract_paper_from_html_regex(self, html_content: str, arxiv_id: str) -> Optional[Paper]:
        """Extract single paper info using regex patterns"""
        
        # Find the HTML section around this arXiv ID
        pattern = rf'.*?{re.escape(arxiv_id)}.*?'
        
        # Try to extract title (look for bold text near arXiv ID)
        title_patterns = [
            rf'{re.escape(arxiv_id)}.*?<.*?>(.*?)</.*?>',
            rf'<.*?font.*?bold.*?>(.*?)</.*?>.*?{re.escape(arxiv_id)}',
            rf'{re.escape(arxiv_id)}.*?title["\']?[^>]*>(.*?)</'
        ]
        
        title = ""
        for pattern in title_patterns:
            match = re.search(pattern, html_content, re.IGNORECASE | re.DOTALL)
            if match:
                title = re.sub(r'<[^>]+>', '', match.group(1)).strip()
                if len(title) > 10:  # Reasonable title length
                    break
        
        # Extract category from patterns like (cs.LG) or (math.OC)
        category_pattern = rf'{re.escape(arxiv_id)}.*?\(([a-z-]+\.[A-Z]+)\)'
        category_match = re.search(category_pattern, html_content, re.IGNORECASE)
        category = category_match.group(1) if category_match else ""
        
        # Basic paper object
        if title:
            return Paper(
                arxiv_id=arxiv_id,
                title=title,
                authors="",  # Hard to extract reliably με regex
                abstract="",  # Will be enriched later if needed
                category=category,
                arxiv_link=f"https://arxiv.org/abs/{arxiv_id}",
                pdf_link=f"https://arxiv.org/pdf/{arxiv_id}",
                source="email"
            )
        
        return None
    
    def _parse_html_paper_block(self, block) -> Optional[Paper]:
        """Parse individual HTML paper block"""
        # Extract number, arXiv ID, category, score
        first_span = block.find('span')
        if not first_span:
            return None
        
        first_text = first_span.get_text()
        pattern = r'\[(\d+)\].*?(\d{4}\.\d{5}).*?\((.*?)\).*?score: ([\d.]+)'
        match = re.search(pattern, first_text)
        
        if not match:
            return None
        
        number = match.group(1)
        arxiv_id = match.group(2)
        category = match.group(3)
        score = match.group(4)
        
        # Extract title
        title_span = block.find('span', style=lambda x: x and 'font-size: 18px; font-weight: bold;' in x)
        title = title_span.get_text().strip() if title_span else ""
        
        # Extract links
        arxiv_link = first_span.find('a')['href'] if first_span.find('a') else ""
        pdf_link = title_span.find('a')['href'] if title_span and title_span.find('a') else ""
        
        # Extract authors, comments, abstract
        spans = block.find_all('span')
        authors = ""
        comments = ""
        abstract = ""
        
        for i, span in enumerate(spans):
            text = span.get_text().strip()
            
            # Authors (usually 3rd span)
            if i == 2 and not text.startswith('[') and 'Comments:' not in text and len(text) < 500:
                authors = text
            
            # Comments
            if 'Comments:' in text:
                comments = text.replace('Comments:', '').strip()
            
            # Abstract (largest text span)
            if len(text) > 100 and not text.startswith('[') and 'Comments:' not in text:
                abstract = text
        
        return Paper(
            number=number,
            arxiv_id=arxiv_id,
            category=category,
            score=score,
            title=title,
            authors=authors,
            comments=comments,
            abstract=abstract,
            arxiv_link=arxiv_link,
            pdf_link=pdf_link,
            source="email"
        )
    
    def _extract_from_text_email(self, text_content: str) -> List[Paper]:
        """Εξαγωγή από plain text email (fallback)"""
        papers = []
        
        # Split by paper entries (look for arXiv patterns)
        paper_pattern = r'(\d{4}\.\d{5})'
        sections = re.split(paper_pattern, text_content)
        
        for i in range(1, len(sections), 2):
            if i+1 < len(sections):
                arxiv_id = sections[i]
                content = sections[i+1]
                
                paper = self._parse_text_paper(arxiv_id, content)
                if paper:
                    papers.append(paper)
        
        return papers
    
    def _parse_text_paper(self, arxiv_id: str, content: str) -> Optional[Paper]:
        """Parse paper από text format"""
        lines = content.strip().split('\n')
        
        title = ""
        authors = ""
        abstract = ""
        category = ""
        
        # Simple heuristic parsing
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
                
            # First substantial line is usually title
            if not title and len(line) > 20:
                title = line
            # Look for author patterns
            elif re.search(r'([A-Z][a-z]+ [A-Z]\. [A-Z][a-z]+)', line):
                authors = line
            # Abstract is usually longer text
            elif len(line) > 100 and not abstract:
                abstract = line
        
        return Paper(
            arxiv_id=arxiv_id,
            title=title,
            authors=authors,
            abstract=abstract,
            category=category,
            source="email"
        )
    
    def search_online(self, query: str, sources: List[str] = ["ArXiv"], 
                     max_results: int = 50, date_filter: str = "Last month") -> List[Paper]:
        """Online search σε ArXiv και Google Scholar"""
        papers = []
        
        if "ArXiv" in sources:
            arxiv_papers = self._search_arxiv(query, max_results, date_filter)
            papers.extend(arxiv_papers)
        
        if "Google Scholar" in sources:
            scholar_papers = self._search_google_scholar(query, max_results, date_filter)
            papers.extend(scholar_papers)
        
        # Remove duplicates based on arXiv ID
        seen_ids = set()
        unique_papers = []
        for paper in papers:
            if paper.arxiv_id not in seen_ids:
                seen_ids.add(paper.arxiv_id)
                unique_papers.append(paper)
        
        return unique_papers
    
    def _search_arxiv(self, query: str, max_results: int, date_filter: str) -> List[Paper]:
        """Search ArXiv API με fallback methods"""
        if not HAS_REQUESTS:
            print("❌ Requests not available - ArXiv search disabled")
            return []
        
        papers = []
        
        try:
            # Convert date filter to date range
            end_date = datetime.now()
            if date_filter == "Last week":
                start_date = end_date - timedelta(weeks=1)
            elif date_filter == "Last month":
                start_date = end_date - timedelta(days=30)
            elif date_filter == "Last 3 months":
                start_date = end_date - timedelta(days=90)
            else:  # Last year
                start_date = end_date - timedelta(days=365)
            
            # Format query for arXiv API
            encoded_query = urllib.parse.quote(query)
            api_url = f"http://export.arxiv.org/api/query?search_query=all:{encoded_query}&start=0&max_results={max_results}&sortBy=submittedDate&sortOrder=descending"
            
            response = requests.get(api_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            if HAS_FEEDPARSER:
                # Use feedparser για proper RSS parsing
                papers = self._parse_arxiv_with_feedparser(response.content, start_date)
            else:
                # Use regex fallback για basic parsing
                papers = self._parse_arxiv_with_regex(response.text, start_date, max_results)
            
            print(f"Found {len(papers)} papers from ArXiv")
            
        except Exception as e:
            print(f"Error searching ArXiv: {e}")
        
        return papers
    
    def _parse_arxiv_with_feedparser(self, content, start_date):
        """Parse ArXiv RSS using feedparser (preferred)"""
        feed = feedparser.parse(content)
        papers = []
        
        for entry in feed.entries:
            # Extract arXiv ID
            arxiv_id = entry.id.split('/')[-1]
            if 'v' in arxiv_id:
                arxiv_id = arxiv_id.split('v')[0]
            
            # Parse published date
            published = datetime.strptime(entry.published, "%Y-%m-%dT%H:%M:%SZ")
            
            # Apply date filter
            if published < start_date:
                continue
            
            # Extract authors
            authors = []
            if hasattr(entry, 'authors'):
                authors = [author.name for author in entry.authors]
            authors_str = ', '.join(authors)
            
            # Extract category
            category = ""
            if hasattr(entry, 'tags'):
                category = entry.tags[0].term if entry.tags else ""
            
            paper = Paper(
                arxiv_id=arxiv_id,
                title=entry.title.replace('\n', ' ').replace('  ', ' ').strip(),
                authors=authors_str,
                abstract=entry.summary.replace('\n', ' ').replace('  ', ' ').strip(),
                category=category,
                arxiv_link=entry.link,
                pdf_link=entry.link.replace('abs', 'pdf'),
                published_date=published.strftime('%Y-%m-%d'),
                source="arxiv"
            )
            
            papers.append(paper)
        
        return papers
    
    def _parse_arxiv_with_regex(self, xml_text: str, start_date, max_results: int) -> List[Paper]:
        """Fallback ArXiv parsing με regex (when feedparser not available)"""
        papers = []
        
        try:
            # Extract entries using regex
            entry_pattern = r'<entry>(.*?)</entry>'
            entries = re.findall(entry_pattern, xml_text, re.DOTALL)
            
            for entry_xml in entries[:max_results]:
                try:
                    paper = self._parse_single_arxiv_entry_regex(entry_xml)
                    if paper:
                        papers.append(paper)
                except Exception as e:
                    print(f"Error parsing ArXiv entry: {e}")
                    continue
            
            print(f"📄 Parsed {len(papers)} ArXiv entries with regex fallback")
            
        except Exception as e:
            print(f"ArXiv regex parsing failed: {e}")
        
        return papers
    
    def _parse_single_arxiv_entry_regex(self, entry_xml: str) -> Optional[Paper]:
        """Parse single ArXiv entry με regex"""
        
        # Extract arXiv ID
        id_match = re.search(r'<id>.*?/([^<]+)</id>', entry_xml)
        if not id_match:
            return None
        arxiv_id = id_match.group(1).split('v')[0]  # Remove version
        
        # Extract title
        title_match = re.search(r'<title>(.*?)</title>', entry_xml, re.DOTALL)
        title = title_match.group(1).strip() if title_match else ""
        title = re.sub(r'\s+', ' ', title)
        
        # Extract summary/abstract
        summary_match = re.search(r'<summary>(.*?)</summary>', entry_xml, re.DOTALL)
        abstract = summary_match.group(1).strip() if summary_match else ""
        abstract = re.sub(r'\s+', ' ', abstract)
        
        # Extract authors (simplified)
        author_pattern = r'<name>(.*?)</name>'
        authors = re.findall(author_pattern, entry_xml)
        authors_str = ', '.join(authors)
        
        # Extract category
        category_match = re.search(r'<category.*?term="([^"]+)"', entry_xml)
        category = category_match.group(1) if category_match else ""
        
        # Extract links
        link_match = re.search(r'<id>(.*?)</id>', entry_xml)
        arxiv_link = link_match.group(1) if link_match else f"https://arxiv.org/abs/{arxiv_id}"
        
        if title and arxiv_id:
            return Paper(
                arxiv_id=arxiv_id,
                title=title,
                authors=authors_str,
                abstract=abstract,
                category=category,
                arxiv_link=arxiv_link,
                pdf_link=f"https://arxiv.org/pdf/{arxiv_id}",
                published_date=datetime.now().strftime('%Y-%m-%d'),
                source="arxiv"
            )
        
        return None
    
    def _create_demo_papers(self) -> List[Paper]:
        """Create demo papers για testing when all parsing fails"""
        demo_papers = [
            Paper(
                arxiv_id="2024.0001",
                title="Demo Paper: Neural Networks for Uncertainty Quantification",
                authors="Demo Author, Test Researcher",
                abstract="This is a demo paper created για testing the Research Triage App when email parsing fails. It demonstrates uncertainty quantification using neural networks.",
                category="cs.LG",
                arxiv_link="https://arxiv.org/abs/2024.0001",
                pdf_link="https://arxiv.org/pdf/2024.0001",
                source="demo"
            ),
            Paper(
                arxiv_id="2024.0002", 
                title="Demo Paper: Physics-Informed Neural Operators για PDE Solving",
                authors="Another Demo Author",
                abstract="A demonstration paper about physics-informed neural operators και their application to solving partial differential equations.",
                category="cs.LG",
                arxiv_link="https://arxiv.org/abs/2024.0002",
                pdf_link="https://arxiv.org/pdf/2024.0002",
                source="demo"
            ),
            Paper(
                arxiv_id="2024.0003",
                title="Demo Paper: Multi-Criteria Decision Making για Research Prioritization",
                authors="Demo Research Team",
                abstract="This demo paper explores multi-criteria decision making approaches για research paper prioritization και triage systems.",
                category="cs.AI",
                arxiv_link="https://arxiv.org/abs/2024.0003", 
                pdf_link="https://arxiv.org/pdf/2024.0003",
                source="demo"
            )
        ]
        
        print("📝 Created demo papers για testing (parsing libraries not available)")
        return demo_papers
    
    def _search_google_scholar(self, query: str, max_results: int, date_filter: str) -> List[Paper]:
        """Search Google Scholar με multiple methods"""
        if not HAS_SCHOLARLY and not HAS_REQUESTS:
            print("❌ Both scholarly and requests unavailable - Google Scholar search disabled")
            return []
        
        papers = []
        
        try:
            if HAS_SCHOLARLY:
                # Method 1: Use scholarly library (preferred)
                papers = self._search_scholar_with_library(query, max_results, date_filter)
            
            if not papers and HAS_REQUESTS:
                # Method 2: Fallback με direct requests
                papers = self._search_scholar_with_requests(query, max_results, date_filter)
            
            print(f"Found {len(papers)} papers from Google Scholar")
            
        except Exception as e:
            print(f"Error searching Google Scholar: {e}")
            print("💡 Note: Google Scholar has anti-bot measures که may limit access")
        
        return papers
    
    def _search_scholar_with_library(self, query: str, max_results: int, date_filter: str) -> List[Paper]:
        """Search Google Scholar using scholarly library"""
        papers = []
        
        try:
            from scholarly import scholarly
            
            # Convert date filter
            year_threshold = self._get_year_threshold(date_filter)
            
            # Search publications
            search_query = scholarly.search_pubs(query)
            
            count = 0
            for pub in search_query:
                if count >= max_results:
                    break
                
                try:
                    # Extract publication details
                    paper = self._parse_scholar_publication(pub, year_threshold)
                    if paper:
                        papers.append(paper)
                        count += 1
                        
                except Exception as e:
                    print(f"Error parsing Scholar publication: {e}")
                    continue
                    
                # Rate limiting για να μην μπλοκάρει το Google
                time.sleep(0.5)
            
            print(f"📚 Extracted {len(papers)} papers from Google Scholar via library")
            
        except Exception as e:
            print(f"Scholar library search failed: {e}")
        
        return papers
    
    def _search_scholar_with_requests(self, query: str, max_results: int, date_filter: str) -> List[Paper]:
        """Fallback Google Scholar search με direct requests"""
        papers = []
        
        try:
            # Google Scholar search URL
            base_url = "https://scholar.google.com/scholar"
            params = {
                'q': query,
                'hl': 'en',
                'as_sdt': '0,5',
                'num': min(max_results, 20)  # Google Scholar limits
            }
            
            # Add date filter
            year_threshold = self._get_year_threshold(date_filter)
            if year_threshold and year_threshold > 2000:
                params['as_ylo'] = year_threshold
            
            # Custom headers για να φαίνεται σαν browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            response = requests.get(base_url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 200:
                papers = self._parse_scholar_html(response.text)
                print(f"📚 Extracted {len(papers)} papers from Google Scholar via web scraping")
            else:
                print(f"Google Scholar returned status {response.status_code}")
                
        except Exception as e:
            print(f"Scholar web scraping failed: {e}")
        
        return papers
    
    def _get_year_threshold(self, date_filter: str) -> Optional[int]:
        """Convert date filter to year threshold"""
        current_year = datetime.now().year
        
        if date_filter == "Last week" or date_filter == "Last month":
            return current_year
        elif date_filter == "Last 3 months":
            return current_year
        elif date_filter == "Last year":
            return current_year - 1
        else:
            return None
    
    def _parse_scholar_publication(self, pub, year_threshold: Optional[int]) -> Optional[Paper]:
        """Parse single Google Scholar publication από scholarly library"""
        try:
            # Extract basic info
            title = pub.get('title', '')
            authors = ', '.join(pub.get('author', []))
            abstract = pub.get('abstract', '')
            year = pub.get('year', None)
            
            # Apply date filter
            if year_threshold and year:
                try:
                    if int(year) < year_threshold:
                        return None
                except (ValueError, TypeError):
                    pass
            
            # Try to find arXiv ID στο publication data
            arxiv_id = ""
            pub_url = pub.get('pub_url', '')
            if 'arxiv.org' in pub_url:
                arxiv_match = re.search(r'arxiv\.org/abs/([^/?]+)', pub_url)
                if arxiv_match:
                    arxiv_id = arxiv_match.group(1)
            
            # Generate unique ID if no arXiv ID
            if not arxiv_id:
                # Use hash of title για unique ID
                import hashlib
                title_hash = hashlib.md5(title.encode()).hexdigest()[:8]
                arxiv_id = f"scholar.{title_hash}"
            
            # Extract other metadata
            venue = pub.get('venue', '')
            citation_count = pub.get('num_citations', 0)
            
            return Paper(
                arxiv_id=arxiv_id,
                title=title,
                authors=authors,
                abstract=abstract,
                category=venue,
                arxiv_link=pub_url if pub_url else f"https://scholar.google.com/scholar?q={urllib.parse.quote(title)}",
                pdf_link=pub_url if pub_url and 'pdf' in pub_url else "",
                published_date=str(year) if year else "",
                source="scholar"
            )
            
        except Exception as e:
            print(f"Error parsing scholar publication: {e}")
            return None
    
    def _parse_scholar_html(self, html_content: str) -> List[Paper]:
        """Parse Google Scholar HTML response"""
        papers = []
        
        try:
            if not HAS_BS4:
                # Regex fallback
                return self._parse_scholar_regex(html_content)
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Find scholar result entries
            results = soup.find_all('div', class_='gs_ri')
            
            for result in results:
                try:
                    paper = self._parse_single_scholar_result(result)
                    if paper:
                        papers.append(paper)
                except Exception as e:
                    print(f"Error parsing scholar result: {e}")
                    continue
            
        except Exception as e:
            print(f"Error parsing Scholar HTML: {e}")
        
        return papers
    
    def _parse_single_scholar_result(self, result_div) -> Optional[Paper]:
        """Parse single Google Scholar result από HTML"""
        try:
            # Extract title
            title_elem = result_div.find('h3', class_='gs_rt')
            if not title_elem:
                return None
            
            title_link = title_elem.find('a')
            title = title_link.get_text() if title_link else title_elem.get_text()
            title = re.sub(r'\s+', ' ', title).strip()
            
            # Extract authors and venue
            authors_elem = result_div.find('div', class_='gs_a')
            authors_text = authors_elem.get_text() if authors_elem else ""
            
            # Parse authors (usually before first ' - ')
            authors = ""
            if ' - ' in authors_text:
                authors = authors_text.split(' - ')[0].strip()
            
            # Extract abstract/snippet
            abstract_elem = result_div.find('div', class_='gs_rs')
            abstract = abstract_elem.get_text() if abstract_elem else ""
            abstract = re.sub(r'\s+', ' ', abstract).strip()
            
            # Try to find arXiv link
            arxiv_id = ""
            arxiv_link = ""
            links = result_div.find_all('a')
            for link in links:
                href = link.get('href', '')
                if 'arxiv.org' in href:
                    arxiv_match = re.search(r'arxiv\.org/abs/([^/?]+)', href)
                    if arxiv_match:
                        arxiv_id = arxiv_match.group(1)
                        arxiv_link = href
                        break
            
            # Generate ID if no arXiv found
            if not arxiv_id:
                import hashlib
                title_hash = hashlib.md5(title.encode()).hexdigest()[:8]
                arxiv_id = f"scholar.{title_hash}"
            
            # Main paper link
            main_link = title_link.get('href') if title_link else ""
            
            return Paper(
                arxiv_id=arxiv_id,
                title=title,
                authors=authors,
                abstract=abstract,
                category="",
                arxiv_link=arxiv_link if arxiv_link else main_link,
                pdf_link=main_link if 'pdf' in main_link else "",
                published_date="",
                source="scholar"
            )
            
        except Exception as e:
            print(f"Error parsing single scholar result: {e}")
            return None
    
    def _parse_scholar_regex(self, html_content: str) -> List[Paper]:
        """Regex fallback για Google Scholar parsing"""
        papers = []
        
        try:
            # Simple regex patterns για Scholar HTML
            title_pattern = r'<h3[^>]*class="gs_rt"[^>]*>.*?<a[^>]*>(.*?)</a>'
            titles = re.findall(title_pattern, html_content, re.DOTALL | re.IGNORECASE)
            
            author_pattern = r'<div[^>]*class="gs_a"[^>]*>(.*?)</div>'
            authors_list = re.findall(author_pattern, html_content, re.DOTALL | re.IGNORECASE)
            
            abstract_pattern = r'<div[^>]*class="gs_rs"[^>]*>(.*?)</div>'
            abstracts = re.findall(abstract_pattern, html_content, re.DOTALL | re.IGNORECASE)
            
            # Combine results
            max_results = min(len(titles), len(authors_list), len(abstracts), 20)
            
            for i in range(max_results):
                try:
                    # Clean up HTML tags
                    title = re.sub(r'<[^>]+>', '', titles[i]).strip()
                    authors = re.sub(r'<[^>]+>', '', authors_list[i]).strip()
                    abstract = re.sub(r'<[^>]+>', '', abstracts[i]).strip()
                    
                    # Parse authors (before first ' - ')
                    if ' - ' in authors:
                        authors = authors.split(' - ')[0]
                    
                    # Generate ID
                    import hashlib
                    title_hash = hashlib.md5(title.encode()).hexdigest()[:8]
                    arxiv_id = f"scholar.{title_hash}"
                    
                    paper = Paper(
                        arxiv_id=arxiv_id,
                        title=title,
                        authors=authors,
                        abstract=abstract,
                        category="",
                        arxiv_link=f"https://scholar.google.com/scholar?q={urllib.parse.quote(title)}",
                        pdf_link="",
                        published_date="",
                        source="scholar"
                    )
                    
                    papers.append(paper)
                    
                except Exception as e:
                    print(f"Error processing scholar regex result {i}: {e}")
                    continue
            
            print(f"📚 Extracted {len(papers)} papers using Scholar regex fallback")
            
        except Exception as e:
            print(f"Scholar regex parsing failed: {e}")
        
        return papers
    
    def enrich_paper_metadata(self, paper: Paper) -> Paper:
        """Enrich paper with additional metadata από ArXiv"""
        if not paper.arxiv_id:
            return paper
        
        try:
            # Get full paper info from ArXiv
            api_url = f"http://export.arxiv.org/api/query?id_list={paper.arxiv_id}"
            response = requests.get(api_url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                feed = feedparser.parse(response.content)
                if feed.entries:
                    entry = feed.entries[0]
                    
                    # Update missing fields
                    if not paper.title and hasattr(entry, 'title'):
                        paper.title = entry.title.replace('\n', ' ').strip()
                    
                    if not paper.abstract and hasattr(entry, 'summary'):
                        paper.abstract = entry.summary.replace('\n', ' ').strip()
                    
                    if not paper.authors and hasattr(entry, 'authors'):
                        authors = [author.name for author in entry.authors]
                        paper.authors = ', '.join(authors)
                    
                    if not paper.category and hasattr(entry, 'tags'):
                        paper.category = entry.tags[0].term if entry.tags else ""
                    
                    if not paper.published_date and hasattr(entry, 'published'):
                        published = datetime.strptime(entry.published, "%Y-%m-%dT%H:%M:%SZ")
                        paper.published_date = published.strftime('%Y-%m-%d')
                    
                    # Generate links if missing
                    if not paper.arxiv_link:
                        paper.arxiv_link = f"https://arxiv.org/abs/{paper.arxiv_id}"
                    if not paper.pdf_link:
                        paper.pdf_link = f"https://arxiv.org/pdf/{paper.arxiv_id}"
        
        except Exception as e:
            print(f"Error enriching metadata for {paper.arxiv_id}: {e}")
        
        return paper
    
    def validate_papers(self, papers: List[Paper]) -> List[Paper]:
        """Validate and clean paper data"""
        valid_papers = []
        
        for paper in papers:
            # Basic validation
            if not paper.title or not paper.arxiv_id:
                continue
            
            # Clean up text
            paper.title = re.sub(r'\s+', ' ', paper.title).strip()
            paper.abstract = re.sub(r'\s+', ' ', paper.abstract).strip()
            paper.authors = re.sub(r'\s+', ' ', paper.authors).strip()
            
            # Validate arXiv ID format
            if not re.match(r'\d{4}\.\d{4,5}', paper.arxiv_id):
                continue
            
            valid_papers.append(paper)
        
        return valid_papers
    
    def get_paper_stats(self, papers: List[Paper]) -> Dict:
        """Get statistics about the paper collection"""
        if not papers:
            return {}
        
        stats = {
            'total_papers': len(papers),
            'categories': {},
            'sources': {},
            'date_range': {},
            'avg_abstract_length': 0
        }
        
        # Category distribution
        for paper in papers:
            category = paper.category or 'unknown'
            stats['categories'][category] = stats['categories'].get(category, 0) + 1
        
        # Source distribution
        for paper in papers:
            source = paper.source or 'unknown'
            stats['sources'][source] = stats['sources'].get(source, 0) + 1
        
        # Abstract length stats
        abstract_lengths = [len(paper.abstract) for paper in papers if paper.abstract]
        if abstract_lengths:
            stats['avg_abstract_length'] = sum(abstract_lengths) / len(abstract_lengths)
        
        return stats

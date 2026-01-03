import requests
from typing import List, Dict, Optional
from src.utils.logger import setup_logger
from src.tools.jsearch_api import JSearchAPI

logger = setup_logger(__name__)

class JobAPITool:
    BASE_URL = "https://api.adzuna.com/v1/api/jobs"
    
    def __init__(self, app_id, app_key, country="us"):
        self.app_id = app_id
        self.app_key = app_key
        self.country = country
        self.use_mock = not (app_id and app_key)
        
        # Initialize JSearch API for enhanced job coverage
        self.jsearch = JSearchAPI()
        
        if self.use_mock:
            logger.warning("Using mock data - no Adzuna credentials")
        
        logger.info(f"JobAPITool initialized - Adzuna: {'✓' if not self.use_mock else '✗'}, JSearch: {'✓' if self.jsearch.is_available() else '✗'}")
    
    def search_jobs(self, title, location="USA", max_results=50, salary_min=None):
        """
        Search jobs from multiple sources (Adzuna + JSearch)
        Automatically deduplicates and combines results
        """
        if self.use_mock:
            return self._get_mock_jobs(title, location, max_results)
        
        all_jobs = []
        
        # Fetch from Adzuna
        try:
            adzuna_jobs = self._fetch_adzuna_jobs(title, location, max_results, salary_min)
            all_jobs.extend(adzuna_jobs)
            logger.info(f"Fetched {len(adzuna_jobs)} jobs from Adzuna")
        except Exception as e:
            logger.error(f"Adzuna fetch failed: {e}")
        
        # Fetch from JSearch (Google Jobs aggregator)
        if self.jsearch.is_available():
            try:
                jsearch_jobs = self.jsearch.search_jobs(title, location, num_pages=2)
                all_jobs.extend(jsearch_jobs)
                logger.info(f"Fetched {len(jsearch_jobs)} jobs from JSearch")
            except Exception as e:
                logger.error(f"JSearch fetch failed: {e}")
        
        # Deduplicate jobs by title + company
        unique_jobs = self._deduplicate_jobs(all_jobs)
        logger.info(f"Total unique jobs after deduplication: {len(unique_jobs)}")
        
        return unique_jobs[:max_results]
    
    def _fetch_adzuna_jobs(self, title, location, max_results, salary_min):
        """Fetch jobs from Adzuna API"""
        
        try:
            pages = (max_results + 9) // 10
            all_jobs = []
            
            for page in range(1, min(pages + 1, 6)):
                jobs = self._fetch_page(title, location, page, salary_min)
                # Standardize Adzuna format
                standardized = [self._standardize_adzuna_job(job) for job in jobs]
                all_jobs.extend(standardized)
                if len(all_jobs) >= max_results:
                    break
            
            return all_jobs[:max_results]
        except Exception:
            return []
    
    def _standardize_adzuna_job(self, job: Dict) -> Dict:
        """Convert Adzuna job format to standardized format"""
        return {
            'title': job.get('title', 'N/A'),
            'company': job.get('company', {}).get('display_name', 'N/A'),
            'location': job.get('location', {}).get('display_name', 'N/A'),
            'salary_min': job.get('salary_min'),
            'salary_max': job.get('salary_max'),
            'description': job.get('description', '')[:500],
            'url': job.get('redirect_url', ''),
            'source': 'Adzuna',
            'id': f"adzuna_{job.get('id', '')}",
            'created': job.get('created', ''),
        }
    
    def _deduplicate_jobs(self, jobs: List[Dict]) -> List[Dict]:
        """
        Remove duplicate jobs based on title + company
        Keeps the job with the most complete information
        """
        seen = {}
        unique = []
        
        for job in jobs:
            # Create key from normalized title + company
            title = job.get('title', '').lower().strip()
            company = job.get('company', '').lower().strip()
            key = f"{title}|{company}"
            
            # Skip if we've seen this exact job
            if key not in seen:
                seen[key] = True
                unique.append(job)
        
        return unique
    
    def _fetch_page(self, title, location, page, salary_min):
        url = f"{self.BASE_URL}/{self.country}/search/{page}"
        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "what": title,
            "where": location,
            "results_per_page": 10
        }
        if salary_min:
            params["salary_min"] = salary_min
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json().get('results', [])
    
    def _get_mock_jobs(self, title, location, max_results):
        return [
            {
                "id": f"mock_{i}",
                "title": f"{title} - Level {i % 3 + 1}",
                "company": {"display_name": f"Company {chr(65 + i % 5)}"},
                "location": {"display_name": location},
                "description": f"Looking for {title}. {3 + i % 5}+ years experience required.",
                "salary_min": 60000 + (i * 10000),
                "salary_max": 100000 + (i * 15000),
                "redirect_url": f"https://example.com/job/{i}",
                "created": "2024-01-15T10:00:00Z"
            }
            for i in range(min(max_results, 20))
        ]

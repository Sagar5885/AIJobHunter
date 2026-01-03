"""
JSearch API Tool - Google Jobs Aggregator via RapidAPI
Provides access to job listings from multiple sources including FAANG companies
"""
import os
import requests
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class JSearchAPI:
    """
    Interface to JSearch API via RapidAPI
    Aggregates jobs from Google Jobs (includes Indeed, LinkedIn, Glassdoor, ZipRecruiter)
    """
    
    def __init__(self):
        self.api_key = os.getenv('RAPIDAPI_KEY')
        self.base_url = "https://jsearch.p.rapidapi.com/search"
        self.headers = {
            "X-RapidAPI-Key": self.api_key if self.api_key else "",
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
        }
        
        # Only consider available if key exists and is not a placeholder
        is_valid_key = (
            self.api_key and 
            self.api_key.strip() and 
            not self.api_key.startswith('your_')
        )
        
        if not is_valid_key:
            logger.info("JSearch API disabled (no valid RAPIDAPI_KEY in .env)")
            self.api_key = None
        else:
            logger.info("JSearch API initialized successfully")
    
    def is_available(self) -> bool:
        """Check if JSearch API is available (API key configured)"""
        return bool(self.api_key)
    
    def search_jobs(
        self, 
        query: str, 
        location: str = "United States",
        num_pages: int = 1,
        date_posted: str = "all"
    ) -> List[Dict]:
        """
        Search for jobs using JSearch API
        
        Args:
            query: Job search query (e.g., "Software Engineer", "Data Scientist")
            location: Geographic location
            num_pages: Number of pages to fetch (each page ~10 jobs)
            date_posted: Filter by date ('all', 'today', '3days', 'week', 'month')
        
        Returns:
            List of job dictionaries in standardized format
        """
        if not self.is_available():
            logger.warning("JSearch API not available (missing RAPIDAPI_KEY)")
            return []
        
        try:
            params = {
                "query": f"{query} in {location}",
                "page": "1",
                "num_pages": str(num_pages),
                "date_posted": date_posted
            }
            
            logger.info(f"Fetching jobs from JSearch: {query} in {location}")
            
            response = requests.get(
                self.base_url,
                headers=self.headers,
                params=params,
                timeout=10
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Extract jobs from response
            jobs = data.get('data', [])
            
            # Convert to standardized format
            standardized_jobs = [self._standardize_job(job) for job in jobs]
            
            logger.info(f"Successfully fetched {len(standardized_jobs)} jobs from JSearch")
            
            return standardized_jobs
            
        except requests.exceptions.RequestException as e:
            logger.error(f"JSearch API request failed: {e}")
            return []
        except Exception as e:
            logger.error(f"JSearch processing error: {e}")
            return []
    
    def _standardize_job(self, job: Dict) -> Dict:
        """
        Convert JSearch API response to standardized format
        
        Args:
            job: Raw job data from JSearch API
        
        Returns:
            Standardized job dictionary
        """
        # Extract salary information
        salary_min = None
        salary_max = None
        
        if job.get('job_min_salary'):
            salary_min = job['job_min_salary']
        if job.get('job_max_salary'):
            salary_max = job['job_max_salary']
        
        # Build location string
        location_parts = []
        if job.get('job_city'):
            location_parts.append(job['job_city'])
        if job.get('job_state'):
            location_parts.append(job['job_state'])
        if job.get('job_country'):
            location_parts.append(job['job_country'])
        
        location = ', '.join(location_parts) if location_parts else 'Remote'
        
        return {
            'title': job.get('job_title', 'N/A'),
            'company': job.get('employer_name', 'N/A'),
            'location': location,
            'salary_min': salary_min,
            'salary_max': salary_max,
            'description': job.get('job_description', '')[:500],  # Truncate for processing
            'url': job.get('job_apply_link') or job.get('job_google_link', ''),
            'source': 'JSearch (Google Jobs)',
            'id': f"jsearch_{job.get('job_id', '')}",
            'posted_at': job.get('job_posted_at_datetime_utc', ''),
            'employment_type': job.get('job_employment_type', 'N/A'),
            'is_remote': job.get('job_is_remote', False),
            'highlights': job.get('job_highlights', {})
        }
    
    def get_job_details(self, job_id: str) -> Optional[Dict]:
        """
        Get detailed information for a specific job
        
        Args:
            job_id: JSearch job ID
        
        Returns:
            Detailed job information or None if not found
        """
        if not self.is_available():
            return None
        
        try:
            url = "https://jsearch.p.rapidapi.com/job-details"
            params = {"job_id": job_id}
            
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=10
            )
            
            response.raise_for_status()
            data = response.json()
            
            job = data.get('data', [{}])[0]
            return self._standardize_job(job) if job else None
            
        except Exception as e:
            logger.error(f"Failed to fetch job details for {job_id}: {e}")
            return None


# Test function
def test_jsearch():
    """Test JSearch API functionality"""
    api = JSearchAPI()
    
    if not api.is_available():
        print("❌ JSearch API not available. Set RAPIDAPI_KEY in .env")
        return
    
    print("✅ JSearch API initialized")
    print("\nTesting job search...")
    
    jobs = api.search_jobs("Software Engineer", "San Francisco, CA")
    
    print(f"\n📊 Found {len(jobs)} jobs")
    
    if jobs:
        print("\n🔍 Sample job:")
        sample = jobs[0]
        print(f"  Title: {sample['title']}")
        print(f"  Company: {sample['company']}")
        print(f"  Location: {sample['location']}")
        print(f"  Source: {sample['source']}")
        print(f"  Remote: {sample.get('is_remote', False)}")


if __name__ == "__main__":
    # Load environment variables for testing
    from dotenv import load_dotenv
    load_dotenv()
    
    test_jsearch()

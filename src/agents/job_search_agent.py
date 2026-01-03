from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Dict, Any
import json
from openai import OpenAI
from src.tools.job_api import JobAPITool
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class JobSearchState(TypedDict):
    query: str
    location: str
    resume_data: Dict[str, Any]
    raw_jobs: List[Dict]
    processed_jobs: List[Dict]
    ai_analysis: str
    match_scores: Dict[str, float]
    error: str


class JobSearchAgent:
    def __init__(self, openai_api_key=None, google_api_key=None, adzuna_app_id=None, adzuna_app_key=None):
        self.openai_api_key = openai_api_key
        self.openai_client = None
        self._workflow = None
        
        self.job_tool = JobAPITool(adzuna_app_id, adzuna_app_key)
        logger.info("JobSearchAgent initialized")
    
    def _get_openai_client(self):
        """Get OpenAI client directly (bypass LangChain)"""
        if self.openai_client is None and self.openai_api_key:
            if self.openai_api_key.strip() and not self.openai_api_key.startswith('your_'):
                try:
                    import openai as openai_module
                    logger.info(f"OpenAI module version: {openai_module.__version__}")
                    logger.info(f"OpenAI module location: {openai_module.__file__}")
                    
                    # Try creating client with just api_key
                    self.openai_client = OpenAI(api_key=self.openai_api_key)
                    logger.info("OpenAI client initialized successfully")
                except Exception as e:
                    import traceback
                    logger.error(f"Failed to initialize OpenAI: {e}")
                    logger.error(f"Full traceback: {traceback.format_exc()}")
                    self.openai_client = None
        return self.openai_client
    
    def _call_openai(self, system_prompt, user_prompt, max_tokens=500):
        """Call OpenAI API directly"""
        client = self._get_openai_client()
        if not client:
            return None
        
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            return None
    
    @property
    def workflow(self):
        """Lazy load workflow"""
        if self._workflow is None:
            self._workflow = self._build_workflow()
        return self._workflow
    
    def _build_workflow(self):
        workflow = StateGraph(JobSearchState)
        workflow.add_node("fetch_jobs", self._fetch_jobs_node)
        workflow.add_node("analyze_jobs", self._analyze_jobs_node)
        workflow.add_node("rank_jobs", self._rank_jobs_node)
        workflow.add_node("generate_summary", self._generate_summary_node)
        workflow.set_entry_point("fetch_jobs")
        workflow.add_edge("fetch_jobs", "analyze_jobs")
        workflow.add_edge("analyze_jobs", "rank_jobs")
        workflow.add_edge("rank_jobs", "generate_summary")
        workflow.add_edge("generate_summary", END)
        return workflow.compile()
    
    def _fetch_jobs_node(self, state):
        try:
            jobs = self.job_tool.search_jobs(state['query'], state['location'], 50)
            state['raw_jobs'] = jobs
        except Exception as e:
            state['error'] = str(e)
            state['raw_jobs'] = []
        return state
    
    def _analyze_jobs_node(self, state):
        if not state['raw_jobs']:
            state['processed_jobs'] = []
            return state
        
        client = self._get_openai_client()
        if not client:
            # Fallback to simple processing
            processed = [self._format_job(job) for job in state['raw_jobs'][:50]]
            state['processed_jobs'] = processed
            logger.info("Processed %d jobs (without AI)", len(processed))
            return state
        
        try:
            # Use AI to analyze jobs
            jobs_to_analyze = state['raw_jobs'][:20]
            
            # Handle both old and new formats
            jobs_summary = json.dumps([{
                'title': job.get('title', 'N/A'),
                'company': job.get('company') if isinstance(job.get('company'), str) else job.get('company', {}).get('display_name', 'N/A'),
                'description': job.get('description', '')[:500]
            } for job in jobs_to_analyze])
            
            system_prompt = "You are a job analysis assistant. Analyze job listings and extract key insights."
            user_prompt = f"""Analyze these jobs for: {state['query']}

Jobs: {jobs_summary}

Provide brief insights about the job market for this role."""
            
            ai_response = self._call_openai(system_prompt, user_prompt, max_tokens=300)
            
            # Process all jobs
            processed = [self._format_job(job) for job in state['raw_jobs'][:50]]
            state['processed_jobs'] = processed
            
            if ai_response:
                logger.info("AI analyzed %d jobs successfully", len(processed))
            else:
                logger.info("Processed %d jobs (AI analysis failed)", len(processed))
            
        except Exception as e:
            logger.error(f"AI analysis failed: {e}, using simple processing")
            processed = [self._format_job(job) for job in state['raw_jobs'][:50]]
            state['processed_jobs'] = processed
        
        return state
    
    def _rank_jobs_node(self, state):
        if not state.get('resume_data') or not state['processed_jobs']:
            state['match_scores'] = {}
            return state
        
        client = self._get_openai_client()
        if not client:
            # Fallback to keyword matching
            match_scores = self._simple_keyword_match(state)
            state['match_scores'] = match_scores
            logger.info("Ranked jobs using keyword matching")
            return state
        
        try:
            # Use AI to match resume to jobs
            resume_data = state['resume_data']
            resume_summary = json.dumps({
                'skills': resume_data.get('skills', []),
                'title': resume_data.get('current_title', ''),
                'experience': resume_data.get('experience', [])
            })
            
            jobs_for_ranking = state['processed_jobs'][:15]
            jobs_summary = json.dumps([{
                'id': i,
                'title': job.get('title', ''),
                'company': job.get('company', ''),
                'description': job.get('description', '')[:300]
            } for i, job in enumerate(jobs_for_ranking)])
            
            system_prompt = """You are an expert job matching assistant.
Analyze the candidate's resume and match against jobs.
Return ONLY a JSON object with job IDs as keys and scores 0-100 as values.
Format: {"0": 85, "1": 72, "2": 90}"""
            
            user_prompt = f"""Resume: {resume_summary}

Jobs: {jobs_summary}

Provide match scores:"""
            
            ai_response = self._call_openai(system_prompt, user_prompt, max_tokens=300)
            
            if ai_response:
                # Parse AI response
                try:
                    content = ai_response.strip()
                    if content.startswith('```'):
                        content = content.split('```')[1]
                        if content.startswith('json'):
                            content = content[4:]
                        content = content.strip()
                    
                    match_scores = json.loads(content)
                    state['match_scores'] = match_scores
                    logger.info("AI ranked %d jobs", len(match_scores))
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse AI scores: {e}")
                    match_scores = self._simple_keyword_match(state)
                    state['match_scores'] = match_scores
            else:
                match_scores = self._simple_keyword_match(state)
                state['match_scores'] = match_scores
                
        except Exception as e:
            logger.error(f"AI ranking failed: {e}")
            match_scores = self._simple_keyword_match(state)
            state['match_scores'] = match_scores
        
        return state
    
    def _simple_keyword_match(self, state):
        """Fallback keyword-based matching"""
        resume_data = state['resume_data']
        resume_skills = [s.lower() for s in resume_data.get('skills', [])]
        resume_title = resume_data.get('current_title', '').lower()
        
        match_scores = {}
        for i, job in enumerate(state['processed_jobs'][:20]):
            score = 50  # Base score
            job_title = job.get('title', '').lower()
            job_desc = job.get('description', '').lower()
            
            if resume_title and resume_title in job_title:
                score += 20
            
            skill_matches = sum(
                1 for skill in resume_skills
                if skill in job_desc or skill in job_title
            )
            score += min(skill_matches * 5, 30)
            
            match_scores[str(i)] = min(score, 100)
        
        return match_scores
    
    def _generate_summary_node(self, state):
        client = self._get_openai_client()
        job_count = len(state['processed_jobs'])
        query = state['query']
        
        if not client:
            # Simple summary without AI
            state['ai_analysis'] = f"Found {job_count} {query} positions."
            return state
        
        try:
            # Get top jobs for summary
            top_jobs = state['processed_jobs'][:10]
            jobs_info = json.dumps([{
                'title': job.get('title', ''),
                'company': job.get('company', ''),
                'salary': job.get('salary', 'Not specified')
            } for job in top_jobs])
            
            system_prompt = "You are a job market analyst. Provide brief, insightful summaries of job search results."
            
            user_prompt = f"""Job Search: {query}
Total Results: {job_count}

Top Jobs: {jobs_info}

Provide a 2-3 sentence summary highlighting:
- Overall market opportunity
- Salary ranges if available
- Key employers hiring"""
            
            ai_response = self._call_openai(system_prompt, user_prompt, max_tokens=200)
            
            if ai_response:
                state['ai_analysis'] = ai_response.strip()
                logger.info("AI generated job search summary")
            else:
                state['ai_analysis'] = f"Found {job_count} {query} positions."
            
        except Exception as e:
            logger.error(f"AI summary failed: {e}")
            state['ai_analysis'] = f"Found {job_count} {query} positions."
        
        return state
    
    def search_jobs(self, query, location="USA", llm_provider="openai", max_results=20):
        initial_state = {
            'query': query,
            'location': location,
            'resume_data': {},
            'raw_jobs': [],
            'processed_jobs': [],
            'ai_analysis': '',
            'match_scores': {},
            'error': ''
        }
        result = self.workflow.invoke(initial_state)
        return self._format_response(result, max_results, llm_provider)
    
    def search_jobs_by_resume(self, resume_data, location="USA", llm_provider="openai", max_results=20):
        query = resume_data.get('current_title', 'Software Engineer')
        initial_state = {
            'query': query,
            'location': location,
            'resume_data': resume_data,
            'raw_jobs': [],
            'processed_jobs': [],
            'ai_analysis': '',
            'match_scores': {},
            'error': ''
        }
        result = self.workflow.invoke(initial_state)
        return self._format_response(result, max_results, llm_provider)
    
    def _format_response(self, result, max_results, llm_provider):
        jobs = result['processed_jobs']
        match_scores = result.get('match_scores', {})
        
        # Sort jobs by match score if available (highest first)
        if match_scores:
            # Add match scores to jobs and sort
            jobs_with_scores = []
            for i, job in enumerate(jobs):
                score = match_scores.get(str(i), 0)
                job['match_score'] = score
                jobs_with_scores.append(job)
            
            # Sort by score descending
            jobs_with_scores.sort(key=lambda x: x['match_score'], reverse=True)
            jobs = jobs_with_scores[:max_results]
            logger.info("Sorted %d jobs by match score", len(jobs))
        else:
            jobs = jobs[:max_results]
        
        salaries = []
        for job in jobs:
            if job.get('salary'):
                # Extract salary from formatted string
                try:
                    salary_parts = job['salary'].replace('$', '').replace(',', '').split(' - ')
                    if len(salary_parts) == 2:
                        avg = (float(salary_parts[0]) + float(salary_parts[1])) / 2
                        salaries.append(avg)
                except:
                    pass
        
        avg_salary = sum(salaries) / len(salaries) if salaries else None
        avg_match = sum(match_scores.values()) / len(match_scores) if match_scores else 0
        
        return {
            'total_jobs': len(result['raw_jobs']),
            'jobs': jobs,  # Already formatted
            'ai_summary': result.get('ai_analysis', ''),
            'average_salary': avg_salary,
            'match_score': avg_match,
            'llm_used': llm_provider.capitalize(),
            'error': result.get('error', '')
        }
    
    def _format_job(self, job):
        """Format job from standardized format (works with both Adzuna and JSearch)"""
        salary_str = None
        if job.get('salary_min') and job.get('salary_max'):
            salary_str = f"${job['salary_min']:,.0f} - ${job['salary_max']:,.0f}"
        
        # Handle both old Adzuna format and new standardized format
        company = job.get('company')
        if isinstance(company, dict):
            company = company.get('display_name', 'N/A')
        
        location = job.get('location')
        if isinstance(location, dict):
            location = location.get('display_name', 'N/A')
        
        return {
            'title': job.get('title', 'N/A'),
            'company': company or 'N/A',
            'location': location or 'N/A',
            'description': (job.get('description', '')[:500] + '...') if job.get('description') else 'No description',
            'salary': salary_str,
            'url': job.get('url') or job.get('redirect_url', ''),
            'created': job.get('created', ''),
            'source': job.get('source', 'Unknown'),
            'ai_analysis': job.get('ai_analysis', '')
        }
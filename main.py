import streamlit as st
import os
from dotenv import load_dotenv
from src.agents.job_search_agent import JobSearchAgent
from src.utils.resume_parser import ResumeParser
import json

load_dotenv()

st.set_page_config(
    page_title="AI Job Search Assistant",
    page_icon="💼",
    layout="wide"
)

if 'search_results' not in st.session_state:
    st.session_state.search_results = None
if 'agent' not in st.session_state:
    st.session_state.agent = None

def initialize_agent():
    try:
        agent = JobSearchAgent(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            adzuna_app_id=os.getenv("ADZUNA_APP_ID"),
            adzuna_app_key=os.getenv("ADZUNA_APP_KEY")
        )
        return agent
    except Exception as e:
        st.error(f"Failed to initialize agent: {str(e)}")
        return None

st.title("💼 AI-Powered Job Search Assistant")
st.markdown("Search for jobs using your job title or upload your resume")

with st.sidebar:
    st.header("⚙️ Configuration")
    llm_provider = st.selectbox(
        "Select AI Provider",
        ["OpenAI (ChatGPT)", "Google (Gemini)", "Both (Ensemble)"]
    )
    location = st.text_input("Location", value="USA")
    
    with st.expander("Advanced Options"):
        max_results = st.slider("Max Results", 5, 50, 20)
        salary_min = st.number_input("Minimum Salary", min_value=0, value=0)

tab1, tab2 = st.tabs(["🔍 Search by Title", "📄 Upload Resume"])

with tab1:
    st.header("Search by Job Title")
    col1, col2 = st.columns([3, 1])
    with col1:
        job_title = st.text_input(
            "Enter job title",
            placeholder="e.g., Software Engineer"
        )
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        search_button = st.button("🔍 Search", type="primary", use_container_width=True)
    
    if search_button and job_title:
        with st.spinner("🤖 AI searching..."):
            if st.session_state.agent is None:
                st.session_state.agent = initialize_agent()
            
            if st.session_state.agent:
                results = st.session_state.agent.search_jobs(
                    query=job_title,
                    location=location,
                    llm_provider=llm_provider.split()[0].lower(),
                    max_results=max_results
                )
                st.session_state.search_results = results

with tab2:
    st.header("Upload Your Resume")
    uploaded_file = st.file_uploader(
        "Choose resume (PDF, DOCX, TXT)",
        type=['pdf', 'docx', 'txt']
    )
    
    col1, col2 = st.columns([3, 1])
    with col2:
        analyze_button = st.button("🎯 Find Jobs", type="primary", use_container_width=True)
    
    if analyze_button and uploaded_file:
        with st.spinner("🤖 Analyzing resume..."):
            if st.session_state.agent is None:
                st.session_state.agent = initialize_agent()
            
            if st.session_state.agent:
                temp_path = f"temp_{uploaded_file.name}"
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                parser = ResumeParser()
                resume_data = parser.parse_resume(temp_path)
                os.remove(temp_path)
                
                with st.expander("📊 Parsed Info"):
                    st.json(resume_data)
                
                results = st.session_state.agent.search_jobs_by_resume(
                    resume_data=resume_data,
                    location=location,
                    llm_provider=llm_provider.split()[0].lower(),
                    max_results=max_results
                )
                st.session_state.search_results = results

if st.session_state.search_results:
    st.divider()
    st.header("📋 Results")
    
    results = st.session_state.search_results
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Jobs", results.get('total_jobs', 0))
    with col2:
        avg_salary = results.get('average_salary', 'N/A')
        st.metric("Avg Salary", f"${avg_salary:,.0f}" if isinstance(avg_salary, (int, float)) else avg_salary)
    with col3:
        st.metric("Match Score", f"{results.get('match_score', 0):.0f}%")
    with col4:
        st.metric("AI Used", results.get('llm_used', 'N/A'))
    
    if results.get('ai_summary'):
        st.info(f"**AI Analysis:** {results['ai_summary']}")
    
    st.subheader("Job Listings")
    
    jobs = results.get('jobs', [])
    for idx, job in enumerate(jobs, 1):
        with st.container():
            col1, col2 = st.columns([3, 1])
            
            with col1:
                # Show match score badge if available
                title_text = f"### {idx}. {job.get('title', 'N/A')}"
                if job.get('match_score'):
                    match_score = job['match_score']
                    if match_score >= 80:
                        badge_color = "green"
                        emoji = "🌟"
                    elif match_score >= 60:
                        badge_color = "orange"
                        emoji = "✨"
                    else:
                        badge_color = "gray"
                        emoji = "📌"
                    title_text += f" <span style='background-color: {badge_color}; color: white; padding: 2px 8px; border-radius: 12px; font-size: 14px;'>{emoji} {match_score:.0f}% Match</span>"
                
                st.markdown(title_text, unsafe_allow_html=True)
                st.markdown(f"**Company:** {job.get('company', 'N/A')}")
                st.markdown(f"**Location:** {job.get('location', 'N/A')}")
                
                # Show job source
                if job.get('source'):
                    source_emoji = "🔵" if "JSearch" in job['source'] else "🟢"
                    st.markdown(f"<small>{source_emoji} <i>{job['source']}</i></small>", unsafe_allow_html=True)
                
                if job.get('description'):
                    with st.expander("Description"):
                        st.write(job['description'])
            
            with col2:
                if job.get('salary'):
                    st.markdown(f"**💰 Salary**")
                    st.markdown(f"{job['salary']}")
                
                if job.get('url'):
                    st.link_button("Apply", job['url'], use_container_width=True)
            
            st.divider()
    
    col1, col2 = st.columns([1, 3])
    with col1:
        st.download_button(
            "📥 Export JSON",
            data=json.dumps(results, indent=2),
            file_name="jobs.json",
            mime="application/json"
        )
    with col2:
        if st.button("🔄 Clear"):
            st.session_state.search_results = None
            st.rerun()

st.divider()
st.markdown("""
<div style='text-align: center; color: gray;'>
    <p>Powered by LangChain, LangGraph, OpenAI & Google Gemini</p>
</div>
""", unsafe_allow_html=True)

# 🤖 AI Job Hunter

**Intelligent Job Search with AI-Powered Resume Matching**

AI-driven job search application that aggregates jobs from multiple sources and ranks them based on your resume using OpenAI GPT-3.5. Features dual-source job fetching (Adzuna + JSearch) for comprehensive coverage including FAANG companies.

---

## 🌟 Key Features

### 🎯 **Dual-Source Job Aggregation**
- **Adzuna API**: Traditional job boards
- **JSearch API (Google Jobs)**: Aggregates Indeed, LinkedIn, Glassdoor, ZipRecruiter
- **30-50 jobs per search** with automatic deduplication
- **FAANG coverage**: Google, Amazon, Meta, Apple, Microsoft, Netflix
- **Startup jobs**: Bay Area and Silicon Valley companies

### 🤖 **AI-Powered Resume Matching**
- Upload resume (PDF, DOCX, TXT)
- **Match scores (0-100%)** powered by OpenAI GPT-3.5
- Intelligent ranking by relevance
- Skills alignment analysis
- Experience level matching

### 📊 **Visual Indicators**
- 🌟 **Green (80-100%)**: Excellent match
- ✨ **Orange (60-79%)**: Good match
- 📌 **Gray (0-59%)**: Partial match
- 🔵 **JSearch** - Google Jobs source
- 🟢 **Adzuna** - Direct job board

### 💡 **AI Market Insights**
- Job market trend analysis
- Salary range insights
- Top employers currently hiring
- In-demand skills identification

---

## �� Quick Start

### Prerequisites
- Python 3.11+
- [OpenAI API key](https://platform.openai.com/api-keys)
- [Adzuna API credentials](https://developer.adzuna.com/)
- [RapidAPI key for JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) (Free - 150 requests/month)

### Installation & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure .env with your API keys
OPENAI_API_KEY=your_key
ADZUNA_APP_ID=your_id
ADZUNA_APP_KEY=your_key
RAPIDAPI_KEY=your_key

# 3. Run application (Python 3.11 required)
/opt/homebrew/bin/python3.11 -m streamlit run main.py
```

**Access at:** http://localhost:8501

---

## �� Usage

**Search by Job Title**: Enter title → Select location → Click Search  
**Resume Matching**: Upload resume → Get AI-powered match scores → Best matches first

---

## 🏗️ Architecture

**Stack**: Streamlit + OpenAI GPT-3.5 + LangChain + LangGraph  
**Sources**: Adzuna API + JSearch API (Google Jobs aggregator)  
**AI Features**: Job analysis, resume matching, market insights

---

## 📊 Performance

- **Jobs per search**: 30-50 (vs 20 single-source)
- **FAANG jobs**: 10-15 with JSearch
- **Speed**: 5-9 seconds total
- **Cost**: $0.002 per search (OpenAI)

---

## 🔑 API Keys

1. **OpenAI**: https://platform.openai.com/api-keys (~$0.002/search)
2. **Adzuna**: https://developer.adzuna.com/ (250 free/month)
3. **JSearch**: https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch (150 free/month)

---

## 🛠️ Troubleshooting

**No JSearch jobs?** Check `RAPIDAPI_KEY` in `.env`  
**OpenAI errors?** Verify API key and credits  
**Match scores missing?** Ensure resume uploaded and AI initialized

**View logs**: `tail -f logs/app.log`

---

## 📁 Project Structure

```
ai-job-search/
├── main.py                      # Streamlit UI
├── requirements.txt             # Dependencies
├── .env                         # API keys
├── README.md                    # Documentation
└── src/
    ├── agents/job_search_agent.py   # AI workflow
    ├── tools/job_api.py             # Multi-source aggregator
    ├── tools/jsearch_api.py         # JSearch integration
    └── utils/resume_parser.py       # Resume parsing
```

---

## 🔧 Key Dependencies

```txt
langchain==0.1.20
openai==1.12.0
httpx==0.24.1  (critical)
streamlit==1.32.0
langgraph==0.0.26
```

---

## 🎯 How It Works

1. **Fetch** jobs from Adzuna + JSearch
2. **Deduplicate** by title + company
3. **Analyze** with OpenAI GPT-3.5
4. **Match** resume skills (0-100%)
5. **Rank** by best match
6. **Display** with visual indicators

---

## 🎓 For Presentations

> "AI Job Hunter uses dual-source job aggregation (Adzuna + Google Jobs) combined with OpenAI GPT-3.5 for intelligent resume matching. Provides 40-100% more jobs with enhanced FAANG coverage and 0-100% AI-powered match scores."

---

## 📞 Quick Commands

```bash
# Start app
/opt/homebrew/bin/python3.11 -m streamlit run main.py

# View logs
tail -f logs/app.log
```

---

## 🚀 Future Enhancements

See [FUTURE_ENHANCEMENTS.md](FUTURE_ENHANCEMENTS.md) for:
- Additional paid job APIs (LinkedIn, ZipRecruiter, Reed, etc.)
- Advanced AI features (cover letter generation, interview prep, salary negotiation)
- Technical improvements (mobile app, Chrome extension, vector database)
- Enterprise features and roadmap

---

**Built with LangChain, LangGraph, OpenAI, and Streamlit**

🚀 http://localhost:8501 | 🤖 OpenAI GPT-3.5 | 📈 Adzuna + JSearch

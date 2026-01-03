import re
from typing import Dict, List
import PyPDF2
import docx
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class ResumeParser:
    def __init__(self):
        self.email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        self.phone_pattern = r'(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        self.skills_keywords = [
            'python', 'java', 'javascript', 'react', 'sql', 'aws', 'docker',
            'kubernetes', 'machine learning', 'data science', 'git', 'agile'
        ]
    
    def parse_resume(self, file_path):
        try:
            if file_path.lower().endswith('.pdf'):
                text = self._extract_from_pdf(file_path)
            elif file_path.lower().endswith('.docx'):
                text = self._extract_from_docx(file_path)
            else:
                text = self._extract_from_txt(file_path)
            
            return self._parse_text(text)
        except Exception as e:
            logger.error(f"Parse error: {e}")
            return self._get_empty_resume_data()
    
    def _extract_from_pdf(self, file_path):
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text
    
    def _extract_from_docx(self, file_path):
        doc = docx.Document(file_path)
        return "\n".join([p.text for p in doc.paragraphs])
    
    def _extract_from_txt(self, file_path):
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    
    def _parse_text(self, text):
        return {
            'name': self._extract_name(text),
            'email': self._extract_email(text),
            'phone': self._extract_phone(text),
            'current_title': self._extract_title(text),
            'desired_role': self._extract_title(text),
            'skills': self._extract_skills(text),
            'experience': [],
            'education': [],
            'raw_text': text[:1000]
        }
    
    def _extract_email(self, text):
        matches = re.findall(self.email_pattern, text)
        return matches[0] if matches else ""
    
    def _extract_phone(self, text):
        matches = re.findall(self.phone_pattern, text)
        return matches[0] if matches else ""
    
    def _extract_name(self, text):
        lines = text.strip().split('\n')
        for line in lines[:5]:
            words = line.strip().split()
            if 2 <= len(words) <= 4:
                return line.strip()
        return "Unknown"
    
    def _extract_skills(self, text):
        text_lower = text.lower()
        found = [s.title() for s in self.skills_keywords if s in text_lower]
        return list(set(found))[:20]
    
    def _extract_title(self, text):
        common_titles = ['Software Engineer', 'Data Scientist', 'Product Manager']
        for title in common_titles:
            if title.lower() in text.lower():
                return title
        return "Software Engineer"
    
    def _get_empty_resume_data(self):
        return {
            'name': '', 'email': '', 'phone': '',
            'current_title': '', 'desired_role': '',
            'skills': [], 'experience': [], 'education': [], 'raw_text': ''
        }

RESUME ANALYZER - QUICK START

1. Extract the zip.
2. Open .streamlit\secrets.toml in Notepad and replace
   paste-your-key-here with your Gemini API key
   (free key: aistudio.google.com -> Get API key).
3. Run the app:
   - Windows: double-click run.bat
   - Git Bash: bash run.sh
   The first run installs everything and opens the app in your browser
   (http://localhost:8501).

PAGES
- Analyze: match score, skills you have, skills to add, what to change, PDF report
- Compare resumes: two resumes against one job
- Rewrite bullets: weak lines rewritten for the job
- Cover letter: written from your resume, editable, PDF or TXT download
- History: every analysis saved, with a score chart
- Job board: save job links and descriptions, check your match
- Applications: track what you applied to and the status

If you see "model not found", set GEMINI_MODEL in secrets.toml to a
current Flash model name from AI Studio.

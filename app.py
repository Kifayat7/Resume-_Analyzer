"""Entry point: page setup, navigation and the shared resume sidebar."""
import streamlit as st

import db
import ui
import views
from resume_parser import extract_text

st.set_page_config(page_title="Resume analyzer", page_icon="📄", layout="wide")
ui.inject_css()
db.init()

# Streamlit forgets a widget's value while its page is off screen. Re-saving
# these keys on every run keeps them when you switch pages.
for key in ("jd_text", "analysis_label", "cover_company", "cover_tone", "cover_text"):
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

P = views.PAGES
P["analyze"] = st.Page(views.page_analyze, title="Analyze", icon=":material/analytics:",
                       url_path="analyze", default=True)
P["compare"] = st.Page(views.page_compare, title="Compare resumes", icon=":material/compare_arrows:",
                       url_path="compare")
P["rewrite"] = st.Page(views.page_rewrite, title="Rewrite bullets", icon=":material/edit_note:",
                       url_path="rewrite")
P["cover"] = st.Page(views.page_cover, title="Cover letter", icon=":material/mail:", url_path="cover")
P["history"] = st.Page(views.page_history, title="History", icon=":material/history:", url_path="history")
P["jobs"] = st.Page(views.page_jobs, title="Job board", icon=":material/work:", url_path="jobs")
P["applications"] = st.Page(views.page_applications, title="Applications", icon=":material/fact_check:",
                            url_path="applications")
nav = st.navigation({
    "Resume tools": [P["analyze"], P["compare"], P["rewrite"], P["cover"], P["history"]],
    "Job search": [P["jobs"], P["applications"]],
})

with st.sidebar:
    st.divider()
    st.subheader("Your resume")
    upload = st.file_uploader("Upload PDF, DOCX or TXT", type=views.FILE_TYPES)
    pasted = st.text_area("Or paste the text", height=120, key="resume_paste")
    resume_text = ""
    if upload:
        try:
            resume_text = extract_text(upload)
        except Exception as e:
            st.error(f"Could not read that file: {e}")
        if not resume_text:
            st.warning("No text found in that file. If it is a scan, paste the text instead.")
    resume_text = resume_text or pasted.strip()
    st.session_state["resume_text"] = resume_text
    if resume_text:
        st.success(f"Resume loaded ({len(resume_text):,} characters)")
    else:
        st.info("Upload or paste your resume to get started.")

nav.run()

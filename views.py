"""One function per page."""
from datetime import date

import pandas as pd
import streamlit as st

import db
import report
import ui
from llm_client import analyze, cover_letter, rewrite
from resume_parser import extract_text

PLATFORMS = ["LinkedIn", "Indeed", "Glassdoor", "Company website", "Other"]
STATUSES = ["Applied", "Interview", "Offer", "Rejected"]
TONES = ["Professional", "Friendly", "Confident"]
FILE_TYPES = ["pdf", "docx", "txt"]
PAGES = {}  # filled in by app.py so pages can link to each other


# ---------- helpers ----------
def first_line(text, n=60):
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:n]
    return "Untitled analysis"


def inputs_ready():
    resume = st.session_state.get("resume_text", "")
    jd = st.session_state.get("jd_text", "").strip()
    if not resume:
        st.warning("Upload or paste your resume in the sidebar first.")
    elif not jd:
        st.warning("Paste a job description first.")
    else:
        return resume, jd
    return None


def run_ai(fn, *args, message="Working on it..."):
    with st.spinner(message):
        try:
            return fn(*args)
        except Exception as e:
            st.error(str(e))
            return None


def jd_box(height=240):
    st.text_area("Job description", height=height, key="jd_text",
                 placeholder="Paste the job description here")


def read_upload(upload):
    if not upload:
        return ""
    try:
        return extract_text(upload)
    except Exception as e:
        st.error(f"Could not read {upload.name}: {e}")
        return ""


def only_in(a, b):
    other = {s.lower() for s in b}
    return [s for s in a if s.lower() not in other]


# ---------- resume tools ----------
def page_analyze():
    ui.header("Analyze your resume",
              "Paste a job description to see your match score, skill gaps and what to change.")
    jd_box()
    st.text_input("Name this analysis (optional)", key="analysis_label",
                  placeholder="For example: Data analyst at Acme")
    if st.button("Analyze resume", type="primary"):
        ready = inputs_ready()
        if ready:
            result = run_ai(analyze, *ready, message="Reading your resume...")
            if result:
                label = st.session_state.get("analysis_label", "").strip() or first_line(ready[1])
                db.add_analysis(label, result)
                st.session_state["last_result"] = (label, result)
    last = st.session_state.get("last_result")
    if last:
        label, result = last
        st.divider()
        ui.show_result(result)
        st.download_button("Download report (PDF)", report.analysis_pdf(result, label),
                           file_name="resume-report.pdf", mime="application/pdf")


def page_compare():
    ui.header("Compare two resumes", "See which version fits the job better.")
    jd_box(180)
    c1, c2 = st.columns(2)
    up_a = c1.file_uploader("Resume A (empty = use the sidebar resume)", type=FILE_TYPES, key="cmp_a")
    up_b = c2.file_uploader("Resume B", type=FILE_TYPES, key="cmp_b")
    if st.button("Compare resumes", type="primary"):
        jd = st.session_state.get("jd_text", "").strip()
        a = read_upload(up_a) or st.session_state.get("resume_text", "")
        b = read_upload(up_b)
        if not jd:
            st.warning("Paste a job description first.")
        elif not a:
            st.warning("Add resume A, or load a resume in the sidebar.")
        elif not b:
            st.warning("Upload resume B.")
        else:
            ra = run_ai(analyze, a, jd, message="Reading resume A...")
            rb = run_ai(analyze, b, jd, message="Reading resume B...") if ra else None
            if ra and rb:
                st.session_state["compare"] = (ra, rb)
                db.add_analysis(f"Resume A: {first_line(jd, 45)}", ra)
                db.add_analysis(f"Resume B: {first_line(jd, 45)}", rb)
    pair = st.session_state.get("compare")
    if pair:
        ra, rb = pair
        sa, sb = ra["match_score"], rb["match_score"]
        st.divider()
        if sa == sb:
            st.info(f"Both resumes score {sa}/100.")
        else:
            st.success(f"Resume {'A' if sa > sb else 'B'} is the stronger match ({max(sa, sb)} vs {min(sa, sb)}).")
        for col, name, r in zip(st.columns(2), ("Resume A", "Resume B"), pair):
            with col:
                st.subheader(name)
                ui.dial(r["match_score"])
                st.write(ui.plain(r["match_summary"]))
                st.markdown("##### Skills to add")
                st.markdown(ui.chips(r["missing_skills"], "gap"), unsafe_allow_html=True)
        st.markdown("##### Skills only one resume shows")
        d1, d2 = st.columns(2)
        d1.markdown("Only in resume A")
        d1.markdown(ui.chips(only_in(ra["matched_skills"], rb["matched_skills"]), "ok"), unsafe_allow_html=True)
        d2.markdown("Only in resume B")
        d2.markdown(ui.chips(only_in(rb["matched_skills"], ra["matched_skills"]), "ok"), unsafe_allow_html=True)


def page_rewrite():
    ui.header("Rewrite weak bullets",
              "The AI picks the weakest lines in your resume and rewrites them for this job.")
    jd_box(200)
    if st.button("Rewrite my bullets", type="primary"):
        ready = inputs_ready()
        if ready:
            data = run_ai(rewrite, *ready, message="Rewriting your bullets...")
            if data:
                st.session_state["rewrite"] = data
    data = st.session_state.get("rewrite")
    if not data:
        return
    st.divider()
    if data["summary"]:
        st.markdown("##### Suggested summary")
        st.code(data["summary"], language=None, wrap_lines=True)
    st.markdown("##### Bullet rewrites")
    for r in data["rewrites"]:
        with st.container(border=True):
            st.caption(r.get("section", "Resume"))
            before, after = st.columns(2)
            before.markdown("**Before**")
            before.write(ui.plain(r.get("original", "")))
            after.markdown("**After**")
            after.code(r.get("improved", ""), language=None, wrap_lines=True)
            st.caption(r.get("why", ""))
    if any("[" in r.get("improved", "") for r in data["rewrites"]):
        st.info("Replace placeholders like [X%] with your real numbers before you use a bullet.")
    lines = [f"Summary:\n{data['summary']}"] if data["summary"] else []
    lines += [f"Before: {r.get('original', '')}\nAfter: {r.get('improved', '')}" for r in data["rewrites"]]
    st.download_button("Download rewrites (TXT)", "\n\n".join(lines), file_name="resume-rewrites.txt")


def page_cover():
    ui.header("Cover letter", "Write a letter for this job from your resume. Edit it, then download.")
    jd_box(200)
    c1, c2 = st.columns(2)
    company = c1.text_input("Company (optional)", key="cover_company")
    tone = c2.selectbox("Tone", TONES, key="cover_tone")
    if st.button("Write cover letter", type="primary"):
        ready = inputs_ready()
        if ready:
            text = run_ai(cover_letter, *ready, company, tone, message="Writing your letter...")
            if text:
                st.session_state["cover_text"] = text
    if st.session_state.get("cover_text"):
        st.divider()
        st.text_area("Your cover letter (you can edit it)", height=430, key="cover_text")
        text = st.session_state["cover_text"]
        d1, d2, _ = st.columns([1, 1, 2])
        d1.download_button("Download PDF", report.text_pdf("Cover letter", text),
                           file_name="cover-letter.pdf", mime="application/pdf")
        d2.download_button("Download TXT", text, file_name="cover-letter.txt")


def page_history():
    ui.header("History", "Every analysis you run is saved here.")
    rows = db.get_analyses()
    if not rows:
        st.info("Nothing here yet. Run an analysis and it will show up here.")
        return
    scores = [r["score"] for r in reversed(rows)]
    m1, m2, m3 = st.columns(3)
    m1.metric("Analyses", len(rows))
    m2.metric("Best score", max(scores))
    m3.metric("Average score", round(sum(scores) / len(scores)))
    if len(scores) > 1:
        chart = pd.DataFrame({"Analysis": range(1, len(scores) + 1), "Score": scores}).set_index("Analysis")
        st.line_chart(chart, height=200)
    for r in rows:
        with st.expander(f"{r['label']} ({r['score']}/100)"):
            st.caption(r["created_at"])
            ui.show_result(r["result"])
            d1, d2, _ = st.columns([1, 1, 2])
            d1.download_button("Download PDF", report.analysis_pdf(r["result"], r["label"]),
                               file_name=f"resume-report-{r['id']}.pdf", mime="application/pdf",
                               key=f"pdf{r['id']}")
            d2.button("Delete", key=f"hd{r['id']}", on_click=db.delete_analysis, args=(r["id"],))


# ---------- job search ----------
def mark_applied(job):
    db.add_application(job["title"], job["company"], job["platform"], job["link"])
    st.toast(f"Logged your application to {job['company']}")


def page_jobs():
    ui.header("Job board", "Save jobs from LinkedIn and other sites, open them, and check your match.")
    with st.expander("Add a job", expanded=not db.get_jobs()):
        with st.form("add_job", clear_on_submit=True):
            c1, c2 = st.columns(2)
            title = c1.text_input("Job title")
            company = c2.text_input("Company")
            platform = c1.selectbox("Platform", PLATFORMS)
            link = c2.text_input("Job link")
            desc = st.text_area("Job description", height=150)
            if st.form_submit_button("Save job"):
                if title and company and link and desc:
                    if not link.startswith("http"):
                        link = "https://" + link
                    db.add_job(title, company, platform, link, desc)
                    st.success("Job saved")
                else:
                    st.error("Fill in the title, company, link and description.")
    jobs = db.get_jobs()
    if not jobs:
        st.info("No jobs yet. Add one above to see it here.")
        return
    for j in jobs:
        with st.container(border=True):
            ui.job_head(j["title"], j["company"], j["platform"])
            st.write(ui.plain(j["description"][:400]) + ("..." if len(j["description"]) > 400 else ""))
            if len(j["description"]) > 400:
                with st.expander("Full description"):
                    st.write(ui.plain(j["description"]))
            b1, b2, b3, b4 = st.columns(4)
            b1.link_button("Open job link", j["link"])
            if b2.button("Analyze my resume", key=f"an{j['id']}"):
                st.session_state["jd_text"] = j["description"]
                st.session_state["analysis_label"] = f"{j['title']} at {j['company']}"
                st.switch_page(PAGES["analyze"])
            b3.button("I applied", key=f"ap{j['id']}", on_click=mark_applied, args=(j,))
            b4.button("Delete job", key=f"del{j['id']}", on_click=db.delete_job, args=(j["id"],))


def page_applications():
    ui.header("Applications", "Track every job you applied to, on this app or anywhere else.")
    with st.expander("Log an application"):
        with st.form("log_application", clear_on_submit=True):
            c1, c2 = st.columns(2)
            title = c1.text_input("Job title")
            company = c2.text_input("Company")
            platform = c1.selectbox("Platform", PLATFORMS)
            status = c2.selectbox("Status", STATUSES)
            link = c1.text_input("Job link (optional)")
            applied_on = c2.date_input("Date applied", value=date.today())
            notes = st.text_input("Notes (optional)")
            if st.form_submit_button("Save application"):
                if title and company:
                    db.add_application(title, company, platform, link, status, notes,
                                       applied_on.isoformat())
                    st.success("Application saved")
                else:
                    st.error("Add a job title and company.")
    df = db.get_applications()
    if df.empty:
        st.info("No applications yet. Log one above or tap 'I applied' on the Job board.")
        return
    counts = df["status"].value_counts()
    for col, s in zip(st.columns(len(STATUSES)), STATUSES):
        col.metric(s, int(counts.get(s, 0)))
    df["Delete"] = False
    edited = st.data_editor(
        df, hide_index=True, key="applications_table",
        disabled=["title", "company", "platform", "link", "applied_on"],
        column_config={
            "id": None,
            "title": "Job title",
            "company": "Company",
            "platform": "Platform",
            "link": st.column_config.LinkColumn("Link"),
            "applied_on": "Date applied",
            "status": st.column_config.SelectboxColumn("Status", options=STATUSES, required=True),
            "notes": "Notes",
            "Delete": st.column_config.CheckboxColumn("Delete"),
        },
    )
    if st.button("Save changes", type="primary"):
        db.save_applications(edited)
        st.rerun()

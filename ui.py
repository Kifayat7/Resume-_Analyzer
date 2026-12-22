"""Look and feel: styles, page header, score dial, chips and the result view."""
import html

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Figtree:wght@400;500;600&display=swap');
.stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button { font-family: 'Figtree', sans-serif; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .dial-in span, .job-title { font-family: 'Bricolage Grotesque', sans-serif; letter-spacing: -0.015em; }
.block-container { padding-top: 2.2rem; max-width: 1080px; }
[data-testid="stSidebar"] { border-right: 1px solid #D9E3E0; }
.stButton > button, .stDownloadButton > button { border-radius: 8px; font-weight: 600; }
.page-head { margin-bottom: 1.5rem; }
.page-head h1 { font-size: 2.1rem; font-weight: 700; line-height: 1.15; margin: 0; padding: 0; color: #14201E; }
.page-head p { margin: .35rem 0 0; color: #51635F; font-size: 1.02rem; max-width: 60ch; }
.stApp h5 { font-size: 1.05rem; font-weight: 600; margin-top: 1.2rem; }
.dial { width: 150px; height: 150px; border-radius: 50%; display: grid; place-items: center; margin: 0 auto;
        background: conic-gradient(var(--c) calc(var(--p) * 1%), #E1E9E6 0); }
.dial-in { width: 118px; height: 118px; border-radius: 50%; background: #fff; display: flex;
           flex-direction: column; align-items: center; justify-content: center; }
.dial-in span { font-size: 2.7rem; font-weight: 700; line-height: 1; color: var(--c); }
.dial-in small { color: #5B6B68; font-size: .78rem; margin-top: .15rem; }
.chip { display: inline-block; padding: .2rem .7rem; margin: .15rem .3rem .15rem 0; border-radius: 999px;
        font-size: .86rem; font-weight: 500; }
.chip.ok { background: #DCEFEA; color: #17504B; }
.chip.gap { background: #F8E3DE; color: #8A2F22; }
.chip.kw { background: #E7E9F5; color: #373B78; }
.tip { border-left: 3px solid #1F5F5B; padding: .1rem 0 .1rem .9rem; margin: .7rem 0; }
.tip b { color: #14201E; }
.tip p { margin: .15rem 0 0; color: #2B3B38; }
.muted { color: #6B7B77; }
.job-title { font-size: 1.2rem; font-weight: 700; color: #14201E; }
.job-meta { color: #51635F; margin: .1rem 0 .6rem; }
.job-meta .chip { margin-left: .6rem; }
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def _e(text):
    """HTML-escape, and keep $ from being read as math by Streamlit's markdown."""
    return html.escape(str(text)).replace("$", "&#36;")


def plain(text):
    """Escape $ so AI text is not rendered as math in st.write / st.markdown."""
    return str(text).replace("$", r"\$")


def header(title, subtitle=""):
    st.markdown(f'<div class="page-head"><h1>{_e(title)}</h1><p>{_e(subtitle)}</p></div>',
                unsafe_allow_html=True)


def score_color(score):
    return "#1F7A5C" if score >= 75 else "#B7791F" if score >= 50 else "#B5412F"


def verdict(score):
    return "Strong match" if score >= 75 else "Partial match" if score >= 50 else "Weak match"


def dial(score):
    st.markdown(
        f'<div class="dial" style="--p:{score};--c:{score_color(score)}"><div class="dial-in">'
        f'<span>{score}</span><small>out of 100</small></div></div>',
        unsafe_allow_html=True)


def chips(items, kind):
    if not items:
        return '<span class="muted">None found</span>'
    return "".join(f'<span class="chip {kind}">{_e(i)}</span>' for i in items)


def job_head(title, company, platform):
    st.markdown(f'<div class="job-title">{_e(title)}</div><div class="job-meta">{_e(company)}'
                f'<span class="chip kw">{_e(platform)}</span></div>', unsafe_allow_html=True)


def show_result(r):
    left, right = st.columns([1, 3], vertical_alignment="center")
    with left:
        dial(r["match_score"])
    with right:
        st.markdown(f"**{verdict(r['match_score'])}**")
        st.write(plain(r["match_summary"]))

    have, add = st.columns(2)
    have.markdown("##### Skills you have")
    have.markdown(chips(r["matched_skills"], "ok"), unsafe_allow_html=True)
    add.markdown("##### Skills to add")
    add.markdown(chips(r["missing_skills"], "gap"), unsafe_allow_html=True)

    st.markdown("##### Your strengths")
    for s in r["strengths"]:
        st.markdown(f"- {plain(s)}")

    st.markdown("##### What to change")
    tips = "".join(
        f'<div class="tip"><b>{_e(t.get("area", "General"))}</b><p>{_e(t.get("suggestion", ""))}</p></div>'
        for t in r["improvement_suggestions"])
    st.markdown(tips or '<span class="muted">No suggestions returned.</span>', unsafe_allow_html=True)

    st.markdown("##### Keywords for applicant tracking systems")
    st.markdown(chips(r["ats_keywords_missing"], "kw"), unsafe_allow_html=True)

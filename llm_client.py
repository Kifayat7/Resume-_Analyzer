"""Calls Gemini for analysis, bullet rewrites and cover letters."""
import json
import os
import re
import time

import streamlit as st
from google import genai
from google.genai import types

import prompts

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def _secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return os.environ.get(name, default)


def _parse_json(text):
    text = re.sub(r"```(?:json)?", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("The model did not return JSON.")
    return json.loads(text[start:end + 1])


def _generate(prompt, as_json=True, temperature=0.2, attempts=3):
    api_key = _secret("GEMINI_API_KEY")
    if not api_key or api_key == "paste-your-key-here":
        raise RuntimeError("Add your key as GEMINI_API_KEY in .streamlit/secrets.toml.")
    client = genai.Client(api_key=api_key)
    model = _secret("GEMINI_MODEL", DEFAULT_MODEL)
    config = types.GenerateContentConfig(
        temperature=temperature,
        response_mime_type="application/json" if as_json else "text/plain",
    )
    error = None
    for _ in range(attempts):
        try:
            text = (client.models.generate_content(model=model, contents=prompt, config=config).text or "").strip()
            if not text:
                raise ValueError("The model returned an empty answer.")
            return _parse_json(text) if as_json else text
        except Exception as e:  # network, quota, bad JSON
            error = e
            time.sleep(1.5)
    raise RuntimeError(f"The AI request failed after {attempts} tries: {error}")


def _list(data, key):
    return [str(x) for x in (data.get(key) or [])]


def _clean(data):
    try:
        score = int(round(float(data.get("match_score", 0))))
    except (TypeError, ValueError):
        score = 0
    suggestions = [s for s in (data.get("improvement_suggestions") or []) if isinstance(s, dict)]
    return {
        "match_score": max(0, min(100, score)),
        "match_summary": str(data.get("match_summary", "")),
        "matched_skills": _list(data, "matched_skills"),
        "missing_skills": _list(data, "missing_skills"),
        "strengths": _list(data, "strengths"),
        "improvement_suggestions": suggestions,
        "ats_keywords_missing": _list(data, "ats_keywords_missing"),
    }


def analyze(resume_text, job_description):
    return _clean(_generate(prompts.build(prompts.ANALYZE, resume_text, job_description)))


def rewrite(resume_text, job_description):
    data = _generate(prompts.build(prompts.REWRITE, resume_text, job_description), temperature=0.4)
    return {
        "summary": str(data.get("summary", "")),
        "rewrites": [r for r in (data.get("rewrites") or []) if isinstance(r, dict)],
    }


def cover_letter(resume_text, job_description, company="", tone="Professional"):
    prompt = prompts.build(
        prompts.COVER, resume_text, job_description,
        company=company.strip() or "Not given (use the job description if it names one)",
        tone=tone,
    )
    return _generate(prompt, as_json=False, temperature=0.7)

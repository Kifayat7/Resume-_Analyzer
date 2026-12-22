"""SQLite storage for jobs, applications and analysis history."""
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "data.db"


def _run(sql, params=(), fetch=False):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()] if fetch else []
        conn.commit()
        return rows


def init():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, company TEXT, platform TEXT, link TEXT, description TEXT);
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT, company TEXT, platform TEXT, link TEXT,
                applied_on TEXT, status TEXT, notes TEXT);
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT, label TEXT, score INTEGER, result TEXT);
            """
        )


# jobs
def add_job(title, company, platform, link, description):
    _run("INSERT INTO jobs (title, company, platform, link, description) VALUES (?,?,?,?,?)",
         (title, company, platform, link, description))


def get_jobs():
    return _run("SELECT * FROM jobs ORDER BY id DESC", fetch=True)


def delete_job(job_id):
    _run("DELETE FROM jobs WHERE id=?", (job_id,))


# applications
def add_application(title, company, platform, link, status="Applied", notes="", applied_on=None):
    _run("INSERT INTO applications (title, company, platform, link, applied_on, status, notes) "
         "VALUES (?,?,?,?,?,?,?)",
         (title, company, platform, link, applied_on or date.today().isoformat(), status, notes))


def get_applications():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        return pd.read_sql_query("SELECT * FROM applications ORDER BY id DESC", conn)


def save_applications(df):
    """Apply status/notes edits and remove rows ticked in the Delete column."""
    for _, r in df.iterrows():
        if r["Delete"]:
            _run("DELETE FROM applications WHERE id=?", (int(r["id"]),))
        else:
            notes = "" if pd.isna(r["notes"]) else r["notes"]
            _run("UPDATE applications SET status=?, notes=? WHERE id=?",
                 (r["status"], notes, int(r["id"])))


# analysis history
def add_analysis(label, result):
    _run("INSERT INTO analyses (created_at, label, score, result) VALUES (?,?,?,?)",
         (datetime.now().strftime("%Y-%m-%d %H:%M"), label, result["match_score"], json.dumps(result)))


def get_analyses():
    rows = _run("SELECT * FROM analyses ORDER BY id DESC", fetch=True)
    for r in rows:
        r["result"] = json.loads(r["result"])
    return rows


def delete_analysis(analysis_id):
    _run("DELETE FROM analyses WHERE id=?", (analysis_id,))

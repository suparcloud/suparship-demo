"""Shipnotes API — the smallest honest backend for demoing suparship.

A guestbook: POST a note, GET the latest notes, and a /api/version endpoint
the frontend renders as a footer — which is what makes promotions VISIBLE:
promote a new tag and the footer changes in staging, then in prod.

Configuration comes entirely from the environment, matching the platform
contract (suparship renders the app's ConfigMap/Secret; the chart mounts them
via envFrom):

    DATABASE_URL  postgresql://user:pass@host:5432/db   (a suparship secret)
    VERSION       baked at image build (ARG VERSION) — not set at runtime
"""

import os
import time
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://demo:demo@localhost:5432/demo")
VERSION = os.environ.get("VERSION", "dev")


def connect() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL, connect_timeout=5)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create the schema on boot, retrying while Postgres warms up — on a fresh
    # env (or a preview) the db component can come Ready after the API pod.
    for attempt in range(30):
        try:
            with connect() as conn:
                conn.execute("SELECT pg_advisory_xact_lock(771420)")
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS notes ("
                    "  id SERIAL PRIMARY KEY,"
                    "  text TEXT NOT NULL,"
                    "  created_at TIMESTAMPTZ NOT NULL DEFAULT now()"
                    ")"
                )
                conn.execute("ALTER TABLE notes ADD COLUMN IF NOT EXISTS word_count INTEGER")
            break
        except psycopg.OperationalError:
            if attempt == 29:
                raise
            time.sleep(2)
    yield


app = FastAPI(lifespan=lifespan)


class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@app.get("/healthz")
def healthz():
    # Liveness/readiness. Deliberately db-independent: a db blip should not
    # make Kubernetes restart the API pods on top of it.
    return {"ok": True}


@app.get("/api/version")
def version():
    return {"version": VERSION}


@app.get("/api/notes")
def list_notes():
    try:
        with connect() as conn:
            rows = conn.execute(
                "SELECT id, text, created_at, word_count FROM notes ORDER BY id DESC LIMIT 50"
            ).fetchall()
    except psycopg.OperationalError as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}") from exc
    return [
        {"id": r[0], "text": r[1], "createdAt": r[2].isoformat(), "wordCount": r[3]} for r in rows
    ]


@app.post("/api/notes", status_code=201)
def add_note(note: NoteIn):
    try:
        with connect() as conn:
            row = conn.execute(
                "INSERT INTO notes (text) VALUES (%s) RETURNING id, text, created_at",
                (note.text,),
            ).fetchone()
    except psycopg.OperationalError as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}") from exc
    return {"id": row[0], "text": row[1], "createdAt": row[2].isoformat(), "wordCount": None}

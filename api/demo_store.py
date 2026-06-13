from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


INITIAL_ALERTS = [
    {
        "id": "alerta-plazo-demo-g11",
        "case_id": "demo-g11-descuento",
        "title": "Plazo inicial vigente",
        "description": "Tu papeleta G11 aún permite pagar con descuento o presentar descargo.",
        "tone": "attention",
        "kind": "deadline",
    },
    {
        "id": "alerta-riesgo-demo-m42",
        "case_id": "demo-m42-riesgo-coactivo",
        "title": "Riesgo coactivo alto",
        "description": "El caso M42 requiere atención prioritaria para evitar medidas cautelares.",
        "tone": "risk",
        "kind": "risk",
    },
]


class DemoStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS submissions (
                    id TEXT PRIMARY KEY,
                    receipt_number TEXT NOT NULL UNIQUE,
                    case_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    user_statement TEXT NOT NULL,
                    checklist_json TEXT NOT NULL,
                    attachments_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS submissions_case_idx
                ON submissions(case_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    tone TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS alerts_case_idx
                ON alerts(case_id, created_at DESC);
                """
            )
            count = connection.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
            if count == 0:
                self._insert_initial_alerts(connection)

    def _insert_initial_alerts(self, connection: sqlite3.Connection) -> None:
        timestamp = now_iso()
        connection.executemany(
            """
            INSERT INTO alerts(id, case_id, title, description, tone, kind, created_at)
            VALUES(:id, :case_id, :title, :description, :tone, :kind, :created_at)
            """,
            [{**alert, "created_at": timestamp} for alert in INITIAL_ALERTS],
        )

    def reset(self) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM submissions")
            connection.execute("DELETE FROM alerts")
            self._insert_initial_alerts(connection)

    def create_submission(
        self,
        *,
        case_id: str,
        action: str,
        summary: str,
        user_statement: str,
        checklist: list[str],
        attachments: list[str],
    ) -> dict[str, Any]:
        with self.connect() as connection:
            sequence = connection.execute("SELECT COUNT(*) FROM submissions").fetchone()[0] + 1
            timestamp = now_iso()
            submission = {
                "id": f"submission-{uuid.uuid4().hex[:12]}",
                "receipt_number": f"DEMO-EXP-{sequence:04d}",
                "case_id": case_id,
                "action": action,
                "status": "submitted",
                "summary": summary,
                "user_statement": user_statement,
                "checklist_json": json.dumps(checklist, ensure_ascii=False),
                "attachments_json": json.dumps(attachments, ensure_ascii=False),
                "created_at": timestamp,
                "updated_at": timestamp,
            }
            connection.execute(
                """
                INSERT INTO submissions(
                    id, receipt_number, case_id, action, status, summary, user_statement,
                    checklist_json, attachments_json, created_at, updated_at
                )
                VALUES(
                    :id, :receipt_number, :case_id, :action, :status, :summary, :user_statement,
                    :checklist_json, :attachments_json, :created_at, :updated_at
                )
                """,
                submission,
            )
            connection.execute(
                """
                INSERT INTO alerts(id, case_id, title, description, tone, kind, created_at)
                VALUES(?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"alert-{uuid.uuid4().hex[:12]}",
                    case_id,
                    "Descargo registrado",
                    f"Tu trámite {submission['receipt_number']} fue registrado correctamente.",
                    "info",
                    "submission_confirmation",
                    timestamp,
                ),
            )
            return deserialize_submission(submission)

    def latest_submission(self, case_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM submissions WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
                (case_id,),
            ).fetchone()
        return deserialize_submission(dict(row)) if row else None

    def get_submission(self, submission_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM submissions WHERE id = ?",
                (submission_id,),
            ).fetchone()
        return deserialize_submission(dict(row)) if row else None

    def list_submissions(self, case_id: str) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM submissions WHERE case_id = ? ORDER BY created_at DESC",
                (case_id,),
            ).fetchall()
        return [deserialize_submission(dict(row)) for row in rows]

    def list_alerts(self) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM alerts ORDER BY created_at DESC, id DESC"
            ).fetchall()
        return [dict(row) for row in rows]


def deserialize_submission(submission: dict[str, Any]) -> dict[str, Any]:
    result = dict(submission)
    result["checklist"] = json.loads(result.pop("checklist_json"))
    result["attachments"] = json.loads(result.pop("attachments_json"))
    return result


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

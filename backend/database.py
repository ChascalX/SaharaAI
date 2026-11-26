"""Lightweight SQLite persistence for WheatAI detection history and analytics."""
from __future__ import annotations

import json
import sqlite3
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DB_PATH


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create database tables if they do not exist."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                predicted_class TEXT NOT NULL,
                category TEXT NOT NULL,
                confidence REAL NOT NULL,
                top_predictions_json TEXT NOT NULL,
                inference_ms REAL NOT NULL DEFAULT 0,
                location_json TEXT NOT NULL DEFAULT '{}',
                advisory_json TEXT,
                advisory_status TEXT NOT NULL DEFAULT 'pending'
            )
            """
        )
        conn.commit()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "filename": row["filename"],
        "image_url": f"/api/uploads/{row['stored_filename']}",
        "predicted_class": row["predicted_class"],
        "category": row["category"],
        "confidence": row["confidence"],
        "top_predictions": json.loads(row["top_predictions_json"]),
        "inference_ms": row["inference_ms"],
        "location": json.loads(row["location_json"] or "{}"),
        "advisory": json.loads(row["advisory_json"]) if row["advisory_json"] else None,
        "advisory_status": row["advisory_status"],
    }


def save_analysis(
    *,
    filename: str,
    stored_filename: str,
    predicted_class: str,
    category: str,
    confidence: float,
    top_predictions: list[dict[str, Any]],
    inference_ms: float,
    location: dict[str, str] | None = None,
) -> dict[str, Any]:
    record_id = uuid.uuid4().hex[:12]
    created_at = datetime.now(timezone.utc).isoformat()
    loc = location or {}
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO analyses (
                id, created_at, filename, stored_filename, predicted_class,
                category, confidence, top_predictions_json, inference_ms,
                location_json, advisory_json, advisory_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 'pending')
            """,
            (
                record_id,
                created_at,
                filename,
                stored_filename,
                predicted_class,
                category,
                float(confidence),
                json.dumps(top_predictions),
                float(inference_ms),
                json.dumps(loc),
            ),
        )
        conn.commit()
    return get_analysis(record_id)  # type: ignore[return-value]


def update_advisory(
    record_id: str,
    *,
    advisory: dict[str, Any],
    advisory_status: str,
    location: dict[str, str] | None = None,
) -> dict[str, Any] | None:
    with _connect() as conn:
        if location is not None:
            conn.execute(
                """
                UPDATE analyses
                SET advisory_json = ?, advisory_status = ?, location_json = ?
                WHERE id = ?
                """,
                (json.dumps(advisory), advisory_status, json.dumps(location), record_id),
            )
        else:
            conn.execute(
                """
                UPDATE analyses
                SET advisory_json = ?, advisory_status = ?
                WHERE id = ?
                """,
                (json.dumps(advisory), advisory_status, record_id),
            )
        conn.commit()
    return get_analysis(record_id)


def list_analyses(
    *,
    search: str = "",
    predicted_class: str = "",
    category: str = "",
    limit: int = 100,
) -> list[dict[str, Any]]:
    query = "SELECT * FROM analyses WHERE 1=1"
    params: list[Any] = []
    if predicted_class and predicted_class.lower() != "all":
        query += " AND predicted_class = ?"
        params.append(predicted_class)
    if category and category.lower() != "all":
        query += " AND category = ?"
        params.append(category.lower())
    if search.strip():
        like = f"%{search.strip()}%"
        query += " AND (predicted_class LIKE ? OR filename LIKE ? OR location_json LIKE ?)"
        params.extend([like, like, like])
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_analysis(record_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (record_id,)).fetchone()
    return _row_to_dict(row) if row else None


def delete_analysis(record_id: str, upload_dir: Path) -> bool:
    with _connect() as conn:
        row = conn.execute(
            "SELECT stored_filename FROM analyses WHERE id = ?", (record_id,)
        ).fetchone()
        if not row:
            return False
        stored_filename = row["stored_filename"]
        conn.execute("DELETE FROM analyses WHERE id = ?", (record_id,))
        conn.commit()

    file_path = upload_dir / stored_filename
    if file_path.exists() and file_path.is_file():
        try:
            file_path.unlink()
        except OSError:
            pass
    return True


def get_dashboard_stats() -> dict[str, Any]:
    """Compute real overview and analytics metrics from stored analyses."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM analyses ORDER BY created_at DESC").fetchall()

    total = len(rows)
    if total == 0:
        return {
            "total_analyses": 0,
            "most_frequent_issue": None,
            "healthy_percentage": None,
            "avg_confidence": None,
            "category_breakdown": {"disease": 0, "pest": 0, "healthy": 0},
            "class_distribution": [],
            "recent_activity": [],
            "confidence_trend": [],
        }

    class_counts: Counter[str] = Counter()
    issue_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    confidences: list[float] = []

    for row in rows:
        cls_name = row["predicted_class"]
        cat = row["category"]
        class_counts[cls_name] += 1
        category_counts[cat] += 1
        if cls_name != "Healthy":
            issue_counts[cls_name] += 1
        confidences.append(float(row["confidence"]))

    healthy_count = category_counts.get("healthy", 0)
    most_frequent = (
        {"name": issue_counts.most_common(1)[0][0], "count": issue_counts.most_common(1)[0][1]}
        if issue_counts
        else None
    )

    class_distribution = [
        {"name": name, "count": count}
        for name, count in class_counts.most_common()
    ]
    recent_activity = [_row_to_dict(r) for r in rows[:6]]
    confidence_trend = [
        {
            "label": r["created_at"][11:16],
            "predicted_class": r["predicted_class"],
            "confidence": round(float(r["confidence"]) * 100, 1),
        }
        for r in reversed(rows[:15])
    ]

    return {
        "total_analyses": total,
        "most_frequent_issue": most_frequent,
        "healthy_percentage": round((healthy_count / total) * 100, 1),
        "avg_confidence": round((sum(confidences) / total) * 100, 1),
        "category_breakdown": {
            "disease": category_counts.get("disease", 0),
            "pest": category_counts.get("pest", 0),
            "healthy": category_counts.get("healthy", 0),
        },
        "class_distribution": class_distribution,
        "recent_activity": recent_activity,
        "confidence_trend": confidence_trend,
    }

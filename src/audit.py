import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional, Any, Dict

# Assuming Citation model is available from the generate module
# This import must match the structure provided in the live context
try:
    from src.generate import Citation
except ImportError:
    # Fallback for testing environment if src/generate is not fully set up
    class Citation:
        def __init__(self, sop_id: str, title: str, section: str):
            self.sop_id = sop_id
            self.title = title
            self.section = section
        def model_dump(self) -> dict:
            return {"sop_id": self.sop_id, "title": self.title, "section": self.section}


DEFAULT_AUDIT_DB = Path("data") / "sop_audit_log.db"

def init_audit_db(db_path: Path = DEFAULT_AUDIT_DB) -> None:
    """
    Initializes the SQLite database and creates the audit table if it does not exist.
    Enables WAL mode for better concurrency and sets up the required schema.
    """
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # 1. Enable WAL mode
        cursor.execute("PRAGMA journal_mode=WAL;")

        # 2. Create the audit table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS query_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_utc TEXT NOT NULL,
                query TEXT NOT NULL,
                retrieved_chunk_ids TEXT NOT NULL,
                retrieved_sop_ids TEXT NOT NULL,
                is_grounded INTEGER NOT NULL,
                citations TEXT NOT NULL,
                inference_latency_ms INTEGER NOT NULL
            );
        """)
        conn.commit()
    finally:
        conn.close()
        
def log_query(
    query: str,
    chunk_ids: List[str],
    sop_ids: List[str],
    is_grounded: bool,
    citations: List[Citation],
    inference_latency_ms: int,
    db_path: Path = DEFAULT_AUDIT_DB,
    timestamp_utc: Optional[str] = None,
) -> int:
    """
    Appends a single audit record to the SQLite database for 21 CFR Part 11 traceability.
    """
    init_audit_db(db_path)

    if timestamp_utc is None:
        timestamp_utc = datetime.now(timezone.utc).isoformat()

    serialized_chunk_ids = json.dumps(chunk_ids)
    serialized_sop_ids = json.dumps(sop_ids)
    serialized_citations = json.dumps([c.model_dump() for c in citations])

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO query_audit_logs (
                timestamp_utc, query, retrieved_chunk_ids, retrieved_sop_ids,
                is_grounded, citations, inference_latency_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp_utc,
                query,
                serialized_chunk_ids,
                serialized_sop_ids,
                int(is_grounded),
                serialized_citations,
                inference_latency_ms,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid or 0)
    finally:
        conn.close()


def get_recent_audits(limit: int = 50, db_path: Path = DEFAULT_AUDIT_DB) -> List[Dict[str, Any]]:
    """
    Retrieves the most recent audit records from the database ordered newest-first.
    """
    path = Path(db_path)
    if not path.exists():
        return []

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT * FROM query_audit_logs ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    results: List[Dict[str, Any]] = []
    for row in rows:
        record: Dict[str, Any] = dict(row)
        record["is_grounded"] = bool(record["is_grounded"])
        record["retrieved_chunk_ids"] = json.loads(record["retrieved_chunk_ids"])
        record["retrieved_sop_ids"] = json.loads(record["retrieved_sop_ids"])
        record["citations"] = json.loads(record["citations"])
        results.append(record)

    return results

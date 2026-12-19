import json
from pathlib import Path

import pytest

# Import the audit functions and the Citation model
from src.audit import (
    init_audit_db,
    log_query,
    get_recent_audits,
    DEFAULT_AUDIT_DB,
)
from src.generate import Citation


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Return a Path to a temporary SQLite database file."""
    return tmp_path / "test_audit.db"


def test_log_and_retrieve_query_audit(tmp_path: Path):
    """Verify that entries are logged and retrieved in newest‑first order."""
    db_path = tmp_path / "test_audit.db"

    # Initialise the database
    init_audit_db(db_path)

    # First entry – grounded, with a citation
    chunk_ids_1 = ["chunk1"]
    sop_ids_1 = ["sop1"]
    citation_1 = Citation(sop_id="SOP-001", title="HPLC Calibration", section="4.2")
    log_query(
        query="What is the HPLC calibration procedure?",
        chunk_ids=chunk_ids_1,
        sop_ids=sop_ids_1,
        is_grounded=True,
        citations=[citation_1],
        inference_latency_ms=123,
        db_path=db_path,
    )

    # Second entry – not grounded, no citations
    chunk_ids_2 = ["chunk2"]
    sop_ids_2 = ["sop2"]
    log_query(
        query="Explain the QC process for HPLC.",
        chunk_ids=chunk_ids_2,
        sop_ids=sop_ids_2,
        is_grounded=False,
        citations=[],
        inference_latency_ms=456,
        db_path=db_path,
    )

    # Retrieve recent audits
    audits = get_recent_audits(limit=10, db_path=db_path)

    # There should be exactly two records, newest first
    assert len(audits) == 2

    # The newest record is the second entry
    newest = audits[0]
    assert newest["query"] == "Explain the QC process for HPLC."
    assert newest["is_grounded"] is False
    assert newest["retrieved_chunk_ids"] == chunk_ids_2
    assert newest["retrieved_sop_ids"] == sop_ids_2
    assert newest["citations"] == []  # no citations
    assert newest["inference_latency_ms"] == 456

    # The older record is the first entry
    older = audits[1]
    assert older["query"] == "What is the HPLC calibration procedure?"
    assert older["is_grounded"] is True
    assert older["retrieved_chunk_ids"] == chunk_ids_1
    assert older["retrieved_sop_ids"] == sop_ids_1
    # Citations should be a list with one dict representation
    assert older["citations"] == [
        {"sop_id": "SOP-001", "title": "HPLC Calibration", "section": "4.2"}
    ]
    assert older["inference_latency_ms"] == 123


def test_get_recent_audits_missing_db_returns_empty(tmp_path: Path):
    """Calling get_recent_audits on a non‑existent database should return an empty list."""
    nonexistent_db = tmp_path / "nonexistent.db"
    audits = get_recent_audits(db_path=nonexistent_db)
    assert audits == []
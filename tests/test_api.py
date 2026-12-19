import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Import the modules that will be patched
import src.api
import src.audit
import src.generate
import src.retrieve


@pytest.fixture
def client(tmp_path, monkeypatch):
    """
    Create a TestClient with the audit DB redirected to a temporary file.
    """
    test_db = Path(tmp_path) / "api_audit.db"
    monkeypatch.setattr(src.audit, "DEFAULT_AUDIT_DB", test_db)
    monkeypatch.setattr(src.api, "init_audit_db", lambda db_path=test_db: src.audit.init_audit_db(db_path=test_db))
    monkeypatch.setattr(src.api, "log_query", lambda **kw: src.audit.log_query(**{**kw, "db_path": test_db}))
    monkeypatch.setattr(src.api, "get_recent_audits", lambda limit=50: src.audit.get_recent_audits(limit=limit, db_path=test_db))

    def fake_generate_answer(query: str, top_k: int):
        return src.generate.TroubleshootingResponse(
            is_grounded=True,
            summary="Calibrate pump",
            troubleshooting_steps=["Flush line"],
            citations=[
                src.generate.Citation(
                    sop_id="SOP-001",
                    title="HPLC",
                    section="3.1",
                )
            ],
        )

    monkeypatch.setattr(src.api, "generate_answer", fake_generate_answer)
    monkeypatch.setattr(src.retrieve, "retrieve_sops", lambda query, top_k=3: [])

    with TestClient(src.api.app) as test_client:
        yield test_client

def test_ask_and_audit(client, tmp_path):
    """
    Verify that a POST /ask request logs the query and that the audit endpoint
    returns the logged record with the expected data.
    """
    # POST /ask
    response = client.post(
        "/ask",
        json={"query": "High pressure error", "top_k": 3},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_grounded"] is True
    assert data["summary"] == "Calibrate pump"

    # GET /audits
    audits_response = client.get("/audits")
    assert audits_response.status_code == 200
    audits = audits_response.json()["audits"]
    assert len(audits) >= 1

    # Find the most recent audit (first in the list)
    recent = audits[0]
    assert recent["query"] == "High pressure error"

    # The audit should contain the citation with sop_id "SOP-001"
    citation_ids = [c["sop_id"] for c in recent.get("citations", [])]
    assert "SOP-001" in citation_ids

    # Ensure the audit DB file was created
    audit_db_path = Path(tmp_path) / "api_audit.db"
    assert audit_db_path.exists()
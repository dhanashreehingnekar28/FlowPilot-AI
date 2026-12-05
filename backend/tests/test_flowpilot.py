import io
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def get_token(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_invalid_file_upload_rejected(client: TestClient):
    token = get_token(client, "operator", "operator123")
    res = client.post(
        "/api/files/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]


def test_csv_upload_and_full_agent_pipeline(client: TestClient):
    op_token = get_token(client, "operator", "operator123")
    rev_token = get_token(client, "reviewer", "reviewer123")

    # 1. Load sample attendance CSV
    res = client.post(
        "/api/files/load-sample/attendance",
        headers={"Authorization": f"Bearer {op_token}"},
    )
    assert res.status_code == 201, res.text
    file_id = res.json()["id"]
    assert res.json()["row_count"] >= 30

    # 2. Preview file
    prev_res = client.get(
        f"/api/files/{file_id}/preview",
        headers={"Authorization": f"Bearer {op_token}"},
    )
    assert prev_res.status_code == 200
    assert len(prev_res.json()["preview_rows"]) == 20

    # 3. Run AI Agent pipeline
    run_res = client.post(
        f"/api/agent/run/{file_id}",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"domain": "attendance", "enable_ml": True, "ml_contamination": 0.08},
    )
    assert run_res.status_code == 200, run_res.text
    job = run_res.json()
    assert job["status"] == "Pending Approval"
    job_id = job["id"]

    # 4. Check results & exceptions
    results_res = client.get(
        f"/api/agent/results/{job_id}",
        headers={"Authorization": f"Bearer {op_token}"},
    )
    assert results_res.status_code == 200
    results = results_res.json()
    assert results["exceptions_count"] > 0
    report_id = results["report_id"]
    assert report_id is not None

    # 5. Download Excel & PDF reports
    for kind in ("processed_excel", "exception_excel", "summary_pdf", "detailed_pdf"):
        dl_res = client.get(
            f"/api/reports/{report_id}/download?file_kind={kind}",
            headers={"Authorization": f"Bearer {op_token}"},
        )
        assert dl_res.status_code == 200
        assert len(dl_res.content) > 100

    # 6. Role enforcement: Operator cannot approve
    forbidden_res = client.post(
        f"/api/approvals/{report_id}/approve",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"edited_status_note": "Trying to self-approve"},
    )
    assert forbidden_res.status_code == 403

    # 7. Reviewer approves report
    approve_res = client.post(
        f"/api/approvals/{report_id}/approve",
        headers={"Authorization": f"Bearer {rev_token}"},
        json={"edited_status_note": "Reviewed and approved by Taylor Chen."},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "Approved"


def test_excel_sample_and_rejection(client: TestClient):
    op_token = get_token(client, "operator", "operator123")
    admin_token = get_token(client, "admin", "admin123")

    res = client.post(
        "/api/files/load-sample/inventory",
        headers={"Authorization": f"Bearer {op_token}"},
    )
    assert res.status_code == 201
    file_data = res.json()
    assert "Inventory_Q4" in file_data["sheet_names"]

    run_res = client.post(
        f"/api/agent/run/{file_data['id']}",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"domain": "inventory", "enable_ml": True, "selected_sheet": "Inventory_Q4"},
    )
    assert run_res.status_code == 200
    job_id = run_res.json()["id"]

    results = client.get(
        f"/api/agent/results/{job_id}",
        headers={"Authorization": f"Bearer {op_token}"},
    ).json()
    report_id = results["report_id"]

    # Reject report
    rej_res = client.post(
        f"/api/approvals/{report_id}/reject",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"rejection_reason": "Negative quantity must be corrected first."},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "Rejected"

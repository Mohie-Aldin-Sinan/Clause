from app.models.clause import Clause
from app.models.contract import Contract, ContractStatus, ContractVersion
from app.models.report import Report
from app.models.user import User, PlanType
from app.core.security import get_password_hash
from conftest import TestingSessionLocal


def create_user_and_contract():
    db = TestingSessionLocal()
    user = User(
        email="growth@example.com",
        hashed_password=get_password_hash("password123"),
        full_name="Growth User",
        company_name="Clause AI",
        plan=PlanType.founder,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    contract = Contract(
        user_id=user.id,
        title="Master Services Agreement.pdf",
        file_key="sample.pdf",
        status=ContractStatus.completed,
        overall_risk_score=0.42,
    )
    db.add(contract)
    db.commit()
    db.refresh(contract)

    report = Report(
        contract_id=contract.id,
        full_analysis={
            "overall_risk_score": 0.42,
            "executive_summary": {"recommendation": "Negotiate highlighted clauses before signing."},
            "clause_analysis": [],
        },
        calculated_risk_score=0.42,
        playbook_violations={},
    )
    db.add(report)
    version = ContractVersion(
        contract_id=contract.id,
        version_number=1,
        file_key="sample.pdf",
        notes="Seeded for collaboration test",
    )
    db.add(version)
    db.commit()
    db.refresh(version)

    clause = Clause(
        contract_version_id=version.id,
        clause_index=0,
        page_number=1,
        raw_text="Each party's liability shall not exceed fees paid in the previous 12 months.",
        clause_type="Cap On Liability",
        risk_score=0.42,
        explanation="Balanced cap language.",
    )
    db.add(clause)
    db.commit()
    db.close()
    return user.email, contract.id


def login(client, email):
    response = client.post("/api/auth/login", data={"username": email, "password": "password123"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_create_negotiation_round_and_share_link(client):
    email, contract_id = create_user_and_contract()
    token = login(client, email)
    headers = {"Authorization": f"Bearer {token}"}

    round_response = client.post(
        f"/api/contracts/{contract_id}/rounds",
        headers=headers,
        json={"notes": "Counterparty asked for broader indemnity.", "ai_diff": {"summary": "Liability expanded"}},
    )
    assert round_response.status_code == 200, round_response.text
    assert round_response.json()["round_number"] == 1

    share_response = client.post(
        f"/api/contracts/{contract_id}/shares",
        headers=headers,
        json={"email": "counterparty@example.com", "can_edit": False, "expires_in_days": 7},
    )
    assert share_response.status_code == 200, share_response.text
    share_payload = share_response.json()
    assert "share_url" in share_payload

    token_value = share_payload["share_url"].rstrip("/").split("/")[-1]
    shared_report_response = client.get(f"/api/contracts/shared/{token_value}")
    assert shared_report_response.status_code == 200, shared_report_response.text
    assert shared_report_response.json()["report"]["calculated_risk_score"] == 0.42

    comment_response = client.post(
        f"/api/contracts/{contract_id}/clauses/0/comments",
        headers=headers,
        json={"content": "We can accept this cap if confidentiality is carved out.", "is_internal": False},
    )
    assert comment_response.status_code == 200, comment_response.text

    decision_response = client.post(
        f"/api/contracts/{contract_id}/clauses/0/decisions",
        headers=headers,
        json={"decision": "counter", "rationale": "Push for a lower cap tied to fees paid."},
    )
    assert decision_response.status_code == 200, decision_response.text
    assert decision_response.json()["decision"] == "counter"

    shared_comment_response = client.post(
        f"/api/contracts/shared/{token_value}/clauses/0/comments",
        json={"author_name": "Counterparty Counsel", "content": "We need a broader carve-out for fraud."},
    )
    assert shared_comment_response.status_code == 200, shared_comment_response.text

    list_shared_comments = client.get(f"/api/contracts/shared/{token_value}/clauses/0/comments")
    assert list_shared_comments.status_code == 200, list_shared_comments.text
    assert len(list_shared_comments.json()) >= 2

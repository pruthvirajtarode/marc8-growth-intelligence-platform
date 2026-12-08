from tests.conftest import login_admin


def test_idempotency_and_pause_resume_and_suppression(client):
    headers = login_admin(client)

    camp = client.post("/api/campaigns", headers=headers, json={"name": "Edge Case Campaign"}).json()
    camp_id = camp["id"]

    # Idempotency key prevents duplicate agent run
    r1 = client.post(
        "/api/markets/research",
        headers=headers,
        json={
            "campaign_id": camp_id,
            "industry": "FinTech",
            "geography": "UK",
            "idempotency_key": "idem-market-001",
        },
    )
    assert r1.status_code == 201
    r2 = client.post(
        "/api/markets/research",
        headers=headers,
        json={
            "campaign_id": camp_id,
            "industry": "FinTech",
            "geography": "UK",
            "idempotency_key": "idem-market-001",
        },
    )
    assert r2.status_code == 201
    assert r1.json()["agent_run_id"] == r2.json()["agent_run_id"]

    # Pause campaign blocks downstream stage execution
    pause = client.post(f"/api/campaigns/{camp_id}/pause", headers=headers)
    assert pause.status_code == 200
    assert pause.json()["status"] == "paused"

    blocked = client.post(
        "/api/icp/generate",
        headers=headers,
        json={"campaign_id": camp_id, "natural_language_input": "FinTech 20 to 100 employees"},
    )
    assert blocked.status_code == 409

    # Resume campaign unblocks stage execution
    resume = client.post(f"/api/campaigns/{camp_id}/resume", headers=headers)
    assert resume.status_code == 200
    unblocked = client.post(
        "/api/icp/generate",
        headers=headers,
        json={"campaign_id": camp_id, "natural_language_input": "FinTech 20 to 100 employees"},
    )
    assert unblocked.status_code == 201

    # Negative opt-out reply suppresses contact automatically
    comp = client.post(
        "/api/companies",
        headers=headers,
        json={"campaign_id": camp_id, "name": "OptOut Corp", "website_url": "https://optout.invalid"},
    ).json()["company"]
    client.post(
        "/api/contacts",
        headers=headers,
        json={"company_id": comp["id"], "full_name": "Sam OptOut", "email": "sam@optout-sandbox.com"},
    )
    lead = client.post(
        "/api/leads/discover",
        headers=headers,
        json={"campaign_id": camp_id, "company_id": comp["id"]},
    ).json()["leads"][0]

    neg = client.post(
        "/api/conversations/ingest-reply",
        headers=headers,
        json={"lead_id": lead["id"], "body": "Please unsubscribe and remove me from your list."},
    )
    assert neg.status_code == 201
    assert neg.json()["conversation"]["classification"] == "negative"

    # Attempt to send outreach to suppressed contact -> 403
    asset = client.post("/api/outreach/generate", headers=headers, json={"lead_id": lead["id"]}).json()["asset"]
    client.post(f"/api/outreach/{asset['id']}/approval", headers=headers, json={"decision": "approved"})
    send_blocked = client.post(f"/api/outreach/{asset['id']}/send", headers=headers)
    assert send_blocked.status_code == 403

from datetime import datetime, timedelta, timezone
from tests.conftest import login_admin


def test_complete_eight_stage_workflow_e2e(client):
    """End-to-end test covering all 17 steps of the M.A.R.C.8 8-stage workflow."""
    headers = login_admin(client)

    # 1. Create Campaign
    camp_resp = client.post(
        "/api/campaigns",
        headers=headers,
        json={
            "name": "Q4 B2B SaaS Growth Sprint",
            "goal": "Book 15 qualified B2B demos",
            "target_service": "Technical SEO & Conversion Optimization",
        },
    )
    assert camp_resp.status_code == 201, camp_resp.text
    campaign_id = camp_resp.json()["id"]

    # 2. Stage 1 — Market Research
    mkt_resp = client.post(
        "/api/markets/research",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "industry": "B2B SaaS",
            "geography": "North America",
            "target_service": "Technical SEO & Conversion Optimization",
        },
    )
    assert mkt_resp.status_code == 201, mkt_resp.text
    assert len(mkt_resp.json()["markets"]) >= 3

    # 3. Stage 2 — ICP Generation from natural language
    icp_resp = client.post(
        "/api/icp/generate",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "natural_language_input": "B2B SaaS companies in North America with 50 to 250 employees targeting VP of Marketing and Head of Growth",
        },
    )
    assert icp_resp.status_code == 201, icp_resp.text
    icp = icp_resp.json()["icp"]
    assert icp["company_size_min"] == 50
    assert icp["company_size_max"] == 250
    assert len(icp["personas"]) >= 1

    # 4. Stage 3 — Add Company & Run 5-Agent Research Suite
    comp_resp = client.post(
        "/api/companies",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "name": "Acme Cloud Systems",
            "website_url": "https://acme-cloud-sandbox.invalid",
            "industry": "B2B SaaS",
            "geography": "North America",
            "employee_count": 120,
        },
    )
    assert comp_resp.status_code == 201, comp_resp.text
    company_id = comp_resp.json()["company"]["id"]

    # Deduplication check on same domain
    dup_resp = client.post(
        "/api/companies",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "name": "Acme Cloud Duplicate",
            "website_url": "https://www.acme-cloud-sandbox.invalid/about",
        },
    )
    assert dup_resp.status_code == 201
    assert dup_resp.json()["deduplicated"] is True
    assert dup_resp.json()["company"]["id"] == company_id

    audit_resp = client.post(
        "/api/research/analyze",
        headers=headers,
        json={"company_id": company_id, "campaign_id": campaign_id},
    )
    assert audit_resp.status_code == 201, audit_resp.text
    audit = audit_resp.json()["audit"]
    assert audit["recommended_service"]
    assert len(audit["evidence_links"]) >= 1
    assert audit["evidence_links"][0]["captured_at"]

    # 5. Stage 4 — Contact Creation + Lead Discovery & Scoring
    contact_resp = client.post(
        "/api/contacts",
        headers=headers,
        json={
            "company_id": company_id,
            "full_name": "Elena Vance",
            "job_title": "VP of Marketing",
            "email": "elena.vance@acme-cloud-sandbox.com",
            "verification_status": "verified",
        },
    )
    assert contact_resp.status_code == 201, contact_resp.text

    lead_resp = client.post(
        "/api/leads/discover",
        headers=headers,
        json={"campaign_id": campaign_id, "company_id": company_id},
    )
    assert lead_resp.status_code == 201, lead_resp.text
    leads = lead_resp.json()["leads"]
    assert len(leads) == 1
    lead_id = leads[0]["id"]
    assert leads[0]["score"] > 60
    assert leads[0]["qualification_rationale"]

    # 6. Stage 5 — Generate Outreach, Verify Unapproved Send Blocked, Approve & Send
    out_resp = client.post(
        "/api/outreach/generate",
        headers=headers,
        json={"lead_id": lead_id, "channel": "email"},
    )
    assert out_resp.status_code == 201, out_resp.text
    asset_id = out_resp.json()["asset"]["id"]
    assert out_resp.json()["asset"]["approval_status"] == "pending_approval"

    # Attempt send BEFORE approval -> MUST be blocked (403)
    blocked_send = client.post(f"/api/outreach/{asset_id}/send", headers=headers)
    assert blocked_send.status_code == 403

    # Approve outreach
    approve_resp = client.post(
        f"/api/outreach/{asset_id}/approval",
        headers=headers,
        json={"decision": "approved", "notes": "Verified evidence and tone."},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["approval_status"] == "approved"

    # Send approved outreach (sandbox)
    send_resp = client.post(f"/api/outreach/{asset_id}/send", headers=headers)
    assert send_resp.status_code == 200, send_resp.text
    assert send_resp.json()["delivery_status"] == "sent_sandbox"

    # 7. Stage 6 — Ingest Inbound Reply & Classify
    reply_resp = client.post(
        "/api/conversations/ingest-reply",
        headers=headers,
        json={
            "lead_id": lead_id,
            "campaign_id": campaign_id,
            "body": "Thanks for sharing the audit! This sounds good — let's schedule a demo next week.",
        },
    )
    assert reply_resp.status_code == 201, reply_resp.text
    conv = reply_resp.json()["conversation"]
    assert conv["classification"] == "positive_interest"
    assert len(conv["messages"]) == 2  # outbound + inbound chronologically

    # 8. Stage 7 — Schedule Meeting (pending_confirmation until provider confirms) + Handoff + CRM Sync
    slot_start = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    meet_resp = client.post(
        "/api/meetings",
        headers=headers,
        json={
            "lead_id": lead_id,
            "title": "Acme Cloud Discovery Demo",
            "scheduled_start": slot_start,
            "duration_minutes": 30,
        },
    )
    assert meet_resp.status_code == 201, meet_resp.text
    meeting = meet_resp.json()
    assert meeting["status"] == "pending_confirmation"
    assert meeting["provider_confirmed"] is False

    confirm_resp = client.post(
        f"/api/meetings/{meeting['id']}/confirm",
        headers=headers,
        json={"meeting_link": "https://meet.example.com/acme-demo"},
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "confirmed"
    assert confirm_resp.json()["provider_confirmed"] is True

    handoff_resp = client.post(
        "/api/handoffs/generate",
        headers=headers,
        json={
            "lead_id": lead_id,
            "meeting_id": meeting["id"],
            "assigned_sales_rep": "Jordan Lee",
            "crm_provider": "hubspot",
        },
    )
    assert handoff_resp.status_code == 201, handoff_resp.text
    handoff_id = handoff_resp.json()["handoff"]["id"]

    sync_resp = client.post(f"/api/handoffs/{handoff_id}/sync-crm", headers=headers)
    assert sync_resp.status_code == 200
    assert sync_resp.json()["crm_sync_status"] == "synced_sandbox"

    # 9. Stage 8 — Record Pipeline vs Actual Closed Revenue + Generate Weekly Growth Report
    rev1 = client.post(
        "/api/analytics/revenue",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "company_id": company_id,
            "lead_id": lead_id,
            "opportunity_name": "Acme Cloud SEO Retainer",
            "stage": "proposal",
            "estimated_pipeline_value": 24000,
            "actual_closed_revenue": 99999,  # Must be ignored because stage != closed_won
        },
    )
    assert rev1.status_code == 201
    assert rev1.json()["actual_closed_revenue"] == 0.0

    rev2 = client.post(
        "/api/analytics/revenue",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "company_id": company_id,
            "lead_id": lead_id,
            "opportunity_name": "Acme Audit Kickoff",
            "stage": "closed_won",
            "estimated_pipeline_value": 8500,
            "actual_closed_revenue": 8500,
        },
    )
    assert rev2.status_code == 201
    assert rev2.json()["actual_closed_revenue"] == 8500.0

    report_resp = client.post(
        "/api/analytics/weekly-report",
        headers=headers,
        json={"campaign_id": campaign_id, "period_label": "Week 1"},
    )
    assert report_resp.status_code == 201
    report = report_resp.json()["report"]
    assert report["metrics"]["meetings_confirmed"] == 1
    assert report["metrics"]["estimated_pipeline_value"] == 32500.0
    assert report["metrics"]["actual_closed_revenue"] == 8500.0

    # Verify Dashboard reflects actual stored data
    dash = client.get("/api/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    kpis = dash.json()["kpis"]
    assert kpis["total_campaigns"] == 1
    assert kpis["companies_discovered"] == 1
    assert kpis["outreach_sent"] == 1
    assert kpis["replies_received"] == 1
    assert kpis["meetings_confirmed"] == 1
    assert kpis["actual_closed_revenue"] == 8500.0

    # Verify Agent Monitoring traces exist
    runs = client.get("/api/agents/runs", headers=headers)
    assert runs.status_code == 200
    assert runs.json()["total"] >= 7


def test_one_click_orchestrated_stages_1_to_5_pipeline(client):
    headers = login_admin(client)
    camp = client.post(
        "/api/campaigns",
        headers=headers,
        json={"name": "One-Click Orchestrated Campaign", "target_service": "B2B SEO Growth"},
    ).json()

    resp = client.post(
        f"/api/campaigns/{camp['id']}/run-pipeline",
        headers=headers,
        json={
            "industry": "FinTech",
            "geography": "United States",
            "target_company_name": "FinScale Demo",
            "target_company_url": "https://finscale-demo.invalid",
        },
    )
    assert resp.status_code == 200, resp.text
    summary = resp.json()["summary"]
    assert summary["markets_created"] >= 3
    assert summary["company_researched"] == "FinScale Demo"
    assert summary["leads_scored"] >= 1
    assert summary["outreach_pending_approval"] >= 1
    assert resp.json()["campaign"]["current_stage"] == 5


def test_canvasa_services_catalogue_and_recommender(client):
    headers = login_admin(client)

    cat = client.get("/api/services", headers=headers)
    assert cat.status_code == 200, cat.text
    data = cat.json()
    assert data["total_divisions"] == 4
    assert data["total_categories"] == 27
    div_names = [d["name"] for d in data["divisions"]]
    assert div_names == [
        "AI Automations",
        "Web & App Development",
        "Performance & Growth Marketing",
        "Branding & Digital Marketing",
    ]

    # Search filter works
    filtered = client.get("/api/services?search=ONDC", headers=headers)
    assert filtered.status_code == 200
    assert len(filtered.json()["divisions"]) == 1

    # Intelligent prospect service recommender
    rec = client.post(
        "/api/services/recommend",
        headers=headers,
        json={
            "company_name": "RetailScale India",
            "industry": "E-Commerce",
            "business_requirements": "Need AI chatbot, WhatsApp commerce, Shopify marketing, and SEO/GEO visibility",
        },
    )
    assert rec.status_code == 200, rec.text
    recs = rec.json()["recommendations"]
    assert len(recs) >= 3
    divisions_recommended = {r["division"] for r in recs}
    assert "AI Automations" in divisions_recommended
    assert "Performance & Growth Marketing" in divisions_recommended

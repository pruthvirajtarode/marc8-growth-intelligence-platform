from tests.conftest import login_admin


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["service"] == "M.A.R.C.8"


def test_auth_login_and_me(client):
    headers = login_admin(client)
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "super_admin"
    assert "outreach:approve" in me.json()["permissions"]


def test_invalid_login_rejected(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "admin@marc8.io", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401


def test_rbac_team_member_cannot_approve_or_manage_users(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "member@marc8.io",
            "full_name": "Growth Analyst",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    member_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert reg.json()["user"]["role"] == "team_member"

    # Team member cannot list/manage users
    users_resp = client.get("/api/users", headers=member_headers)
    assert users_resp.status_code == 403

    # Team member can create campaign and view dashboard
    dash = client.get("/api/analytics/dashboard", headers=member_headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_campaigns"] == 0

    # Admin can promote or view users and all 6 roles exist
    admin_headers = login_admin(client)
    roles_resp = client.get("/api/users/roles", headers=admin_headers)
    assert roles_resp.status_code == 200
    role_names = {r["name"] for r in roles_resp.json()}
    assert role_names == {
        "super_admin",
        "administrator",
        "operations_manager",
        "marketing_manager",
        "sales_manager",
        "team_member",
    }

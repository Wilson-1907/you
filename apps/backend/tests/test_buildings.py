import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import create_access_token

pytestmark = pytest.mark.asyncio

# ==========================================
# TEST HELPERS
# ==========================================

async def setup_user(async_client: AsyncClient, email: str, role: str = "normal_user") -> tuple[int, dict]:
    """Registers a user and returns their database ID and authorization headers."""
    reg_resp = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "password123", "full_name": email.split("@")[0]}
    )
    user_id = reg_resp.json()["id"]

    token = create_access_token(subject=str(user_id), role=role)
    headers = {"Authorization": f"Bearer {token}"}
    
    return user_id, headers

# ==========================================
# BUILDING CREATION & VISIBILITY
# ==========================================

async def test_create_building_permissions(async_client: AsyncClient):
    """Ensure only super_admins can provision new buildings."""
    _, admin_headers = await setup_user(async_client, "admin@platform.com", role="super_admin")
    _, user_headers = await setup_user(async_client, "user@normal.com", role="normal_user")

    payload = {
        "name": "Nova Pioneer Innovation Center",
        "is_public": True,
        "boundary_geom": {
            "type": "Polygon",
            "coordinates": [[[36.8, -1.2], [36.9, -1.2], [36.9, -1.3], [36.8, -1.3], [36.8, -1.2]]]
        }
    }

    reject_resp = await async_client.post("/api/v1/buildings", json=payload, headers=user_headers)
    assert reject_resp.status_code == 403

    success_resp = await async_client.post("/api/v1/buildings", json=payload, headers=admin_headers)
    assert success_resp.status_code == 201
    assert success_resp.json()["name"] == payload["name"]

async def test_zero_knowledge_visibility(async_client: AsyncClient):
    """Test ADR-023: Users cannot see private buildings unless assigned."""
    _, admin_headers = await setup_user(async_client, "super@platform.com", role="super_admin")
    _, user_headers = await setup_user(async_client, "bystander@normal.com", role="normal_user")

    pub_resp = await async_client.post(
        "/api/v1/buildings", 
        json={"name": "Public Library", "is_public": True}, 
        headers=admin_headers
    )
    priv_resp = await async_client.post(
        "/api/v1/buildings", 
        json={"name": "Secret Data Center", "is_public": False}, 
        headers=admin_headers
    )
    
    private_id = priv_resp.json()["id"]

    list_resp = await async_client.get("/api/v1/buildings", headers=user_headers)
    assert list_resp.status_code == 200
    building_names = [b["name"] for b in list_resp.json()]
    assert "Public Library" in building_names
    assert "Secret Data Center" not in building_names

    get_resp = await async_client.get(f"/api/v1/buildings/{private_id}", headers=user_headers)
    assert get_resp.status_code == 404

# ==========================================
# STAFF MANAGEMENT
# ==========================================

async def test_staff_assignment_and_rbac(async_client: AsyncClient):
    """Ensure staff can be added and domain-level RBAC is enforced."""
    _, super_headers = await setup_user(async_client, "founder@platform.com", role="super_admin")
    _, admin_headers = await setup_user(async_client, "building_admin@local.com")
    _, editor_headers = await setup_user(async_client, "building_editor@local.com")
    _, viewer_headers = await setup_user(async_client, "building_viewer@local.com")

    b_resp = await async_client.post(
        "/api/v1/buildings", 
        json={"name": "Moringa Tech Hub", "is_public": False}, 
        headers=super_headers
    )
    b_id = b_resp.json()["id"]

    add_admin_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "building_admin@local.com", "role": "admin"},
        headers=super_headers
    )
    assert add_admin_resp.status_code == 201

    await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "building_editor@local.com", "role": "editor"},
        headers=admin_headers
    )
    await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "building_viewer@local.com", "role": "viewer"},
        headers=admin_headers
    )

    editor_fail = await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "founder@platform.com", "role": "viewer"},
        headers=editor_headers
    )
    assert editor_fail.status_code == 403

# ==========================================
# ACCESS POINTS (Domain Actions)
# ==========================================

async def test_create_access_point_rbac(async_client: AsyncClient, db_session: AsyncSession):
    """Test that only admins and editors can create access points."""
    
    _, super_headers = await setup_user(async_client, "root@platform.com", role="super_admin")
    _, admin_headers = await setup_user(async_client, "manager@local.com")
    _, viewer_headers = await setup_user(async_client, "guest@local.com")

    # 1. Provision the building first so we have a valid building_id
    b_resp = await async_client.post(
        "/api/v1/buildings", 
        json={"name": "Matatu Hub", "is_public": False}, 
        headers=super_headers
    )
    b_id = b_resp.json()["id"]

    # 2. Scaffold the relational dependencies using exact NOT NULL constraints
    await db_session.execute(text(f"""
        INSERT INTO floors (id, building_id, floor_index, floor_name, scale_ppm) 
        VALUES (1, {b_id}, 0.0, 'Ground Floor', 50.0) 
        ON CONFLICT (id) DO NOTHING;
    """))
    
    # Node geom requires SRID 0 for pixel coordinates, and node_type requires a valid constraint string
    await db_session.execute(text("""
        INSERT INTO nodes (id, floor_id, geom, node_type, access_level) 
        VALUES (1, 1, ST_SetSRID(ST_MakePoint(100, 100), 0), 'destination', 'public') 
        ON CONFLICT (id) DO NOTHING;
    """))
    await db_session.commit()

    # 3. Assign staff roles
    await async_client.post(f"/api/v1/buildings/{b_id}/staff", json={"email": "manager@local.com", "role": "admin"}, headers=super_headers)
    await async_client.post(f"/api/v1/buildings/{b_id}/staff", json={"email": "guest@local.com", "role": "viewer"}, headers=super_headers)

    ap_payload = {
        "name": "Main Entrance",
        "is_entrance": True,
        "is_exit": True,
        "node_id": 1,
        "geom": {
            "type": "Point",
            "coordinates": [36.8219, -1.2921]  # AccessPoint uses SRID 4326
        }
    }

    # Viewer tries to add an access point (should fail)
    viewer_resp = await async_client.post(f"/api/v1/buildings/{b_id}/access-points", json=ap_payload, headers=viewer_headers)
    assert viewer_resp.status_code == 403

    # Admin tries to add an access point (should succeed)
    admin_resp = await async_client.post(f"/api/v1/buildings/{b_id}/access-points", json=ap_payload, headers=admin_headers)
    assert admin_resp.status_code == 201
    assert admin_resp.json()["name"] == "Main Entrance"

# ==========================================
# EDGE CASES & VULNERABILITY TESTS
# ==========================================

async def test_staff_assignment_edge_cases(async_client: AsyncClient):
    """Test ghost user rejection and double-promotion prevention."""
    _, super_headers = await setup_user(async_client, "edge_admin@platform.com", role="super_admin")
    real_user_id, _ = await setup_user(async_client, "real_staff@local.com")

    b_resp = await async_client.post(
        "/api/v1/buildings", 
        json={"name": "Edge Case Hub", "is_public": False}, 
        headers=super_headers
    )
    b_id = b_resp.json()["id"]

    # 1. The Ghost User: Assigning an email that doesn't exist in Identity
    ghost_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "nobody@nowhere.com", "role": "viewer"},
        headers=super_headers
    )
    assert ghost_resp.status_code == 404
    assert "not found" in ghost_resp.json()["message"].lower()

    # 2. The Double Promotion: Assigning a user twice
    await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "real_staff@local.com", "role": "viewer"},
        headers=super_headers
    )
    
    double_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/staff",
        json={"email": "real_staff@local.com", "role": "editor"},
        headers=super_headers
    )
    assert double_resp.status_code == 400
    assert "already assigned" in double_resp.json()["message"].lower()

async def test_spatial_garbage_validation(async_client: AsyncClient):
    """Ensure Pydantic catches malformed GeoJSON before it hits PostGIS."""
    _, super_headers = await setup_user(async_client, "geo_admin@platform.com", role="super_admin")

    # Pass a Point coordinate array to a Polygon field
    bad_payload = {
        "name": "Bad Geometry Building",
        "is_public": True,
        "boundary_geom": {
            "type": "Polygon",
            "coordinates": [36.8, -1.2] # Invalid depth for a Polygon
        }
    }

    resp = await async_client.post("/api/v1/buildings", json=bad_payload, headers=super_headers)
    assert resp.status_code == 422 # FastAPI validation error

async def test_multi_tenant_node_bleed(async_client: AsyncClient, db_session: AsyncSession):
    """CRITICAL: Ensure Building A cannot link its doors to a Node in Building B."""
    _, super_headers = await setup_user(async_client, "tenant_admin@platform.com", role="super_admin")

    # 1. Scaffold Building A and Node A
    b_a_resp = await async_client.post("/api/v1/buildings", json={"name": "Building A"}, headers=super_headers)
    b_a_id = b_a_resp.json()["id"]
    await db_session.execute(text(f"INSERT INTO floors (id, building_id, floor_index, floor_name, scale_ppm) VALUES (10, {b_a_id}, 0.0, 'G', 50.0) ON CONFLICT DO NOTHING;"))
    await db_session.execute(text("INSERT INTO nodes (id, floor_id, geom, node_type, access_level) VALUES (10, 10, ST_SetSRID(ST_MakePoint(0, 0), 0), 'destination', 'public') ON CONFLICT DO NOTHING;"))

    # 2. Scaffold Building B and Node B
    b_b_resp = await async_client.post("/api/v1/buildings", json={"name": "Building B"}, headers=super_headers)
    b_b_id = b_b_resp.json()["id"]
    await db_session.execute(text(f"INSERT INTO floors (id, building_id, floor_index, floor_name, scale_ppm) VALUES (20, {b_b_id}, 0.0, 'G', 50.0) ON CONFLICT DO NOTHING;"))
    await db_session.execute(text("INSERT INTO nodes (id, floor_id, geom, node_type, access_level) VALUES (20, 20, ST_SetSRID(ST_MakePoint(0, 0), 0), 'destination', 'public') ON CONFLICT DO NOTHING;"))
    await db_session.commit()

    # 3. Add a local admin to Building A
    _, admin_a_headers = await setup_user(async_client, "admin_a@local.com")
    await async_client.post(f"/api/v1/buildings/{b_a_id}/staff", json={"email": "admin_a@local.com", "role": "admin"}, headers=super_headers)

    # 4. Admin A tries to create an Access Point in Building A, but targets Node 20 (Building B's node)
    malicious_payload = {
        "name": "Hacked Door",
        "is_entrance": True,
        "is_exit": True,
        "node_id": 20, # The exploit attempt
        "geom": {"type": "Point", "coordinates": [36.0, -1.0]}
    }

    resp = await async_client.post(f"/api/v1/buildings/{b_a_id}/access-points", json=malicious_payload, headers=admin_a_headers)
    
    # This SHOULD be rejected (400 or 403). If it returns 201, you have a data bleed vulnerability.
    assert resp.status_code in [400, 403, 404]
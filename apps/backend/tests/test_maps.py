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
    
    # If the registration fails (e.g., user exists, password too weak), print the error
    if reg_resp.status_code != 201:
        raise RuntimeError(f"Failed to register user {email}: {reg_resp.status_code} - {reg_resp.text}")
        
    user_id = reg_resp.json()["id"]

    token = create_access_token(subject=str(user_id), role=role)
    headers = {"Authorization": f"Bearer {token}"}
    
    return user_id, headers

async def setup_building(async_client: AsyncClient, super_headers: dict, name: str = "Test Building", is_public: bool = False) -> int:
    """Helper to provision a building."""
    resp = await async_client.post("/api/v1/buildings", json={"name": name, "is_public": is_public}, headers=super_headers)
    return resp.json()["id"]

# ==========================================
# FLOORS (The Canvas)
# ==========================================

async def test_create_floor_rbac(async_client: AsyncClient):
    """Ensure only admins/editors can create floors."""
    _, super_headers = await setup_user(async_client, "root@platform.com", role="super_admin")
    _, admin_headers = await setup_user(async_client, "admin@local.com")
    _, viewer_headers = await setup_user(async_client, "viewer@local.com")

    b_id = await setup_building(async_client, super_headers)
    await async_client.post(f"/api/v1/buildings/{b_id}/staff", json={"email": "admin@local.com", "role": "admin"}, headers=super_headers)
    await async_client.post(f"/api/v1/buildings/{b_id}/staff", json={"email": "viewer@local.com", "role": "viewer"}, headers=super_headers)

    payload = {
        "floor_index": 0.0,
        "floor_name": "Ground Floor",
        "is_default": True,
        "scale_ppm": 50.0
    }

    # Viewer fails
    viewer_resp = await async_client.post(f"/api/v1/buildings/{b_id}/floors", json=payload, headers=viewer_headers)
    assert viewer_resp.status_code == 403

    # Admin succeeds
    admin_resp = await async_client.post(f"/api/v1/buildings/{b_id}/floors", json=payload, headers=admin_headers)
    assert admin_resp.status_code == 201
    assert admin_resp.json()["floor_name"] == "Ground Floor"

async def test_floor_highlander_rule(async_client: AsyncClient):
    """Ensure only one floor can be the default per building."""
    _, super_headers = await setup_user(async_client, "admin2@platform.com", role="super_admin")
    b_id = await setup_building(async_client, super_headers)

    # 1. Create first default floor
    f1_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/floors", 
        json={"floor_index": 0.0, "floor_name": "Lobby", "is_default": True, "scale_ppm": 50.0}, 
        headers=super_headers
    )
    
    # 2. Create second default floor
    f2_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/floors", 
        json={"floor_index": 1.0, "floor_name": "Mezzanine", "is_default": True, "scale_ppm": 50.0}, 
        headers=super_headers
    )

    assert f1_resp.status_code == 201
    assert f2_resp.status_code == 201

    # 3. Fetch list and verify Lobby was silently demoted
    list_resp = await async_client.get(f"/api/v1/buildings/{b_id}/floors", headers=super_headers)
    floors = list_resp.json()
    
    lobby = next(f for f in floors if f["floor_name"] == "Lobby")
    mezzanine = next(f for f in floors if f["floor_name"] == "Mezzanine")
    
    assert lobby["is_default"] is False
    assert mezzanine["is_default"] is True

async def test_floor_visibility_cascade(async_client: AsyncClient):
    """Test ADR-023 propagates down to the maps module."""
    _, super_headers = await setup_user(async_client, "admin3@platform.com", role="super_admin")
    _, random_user_headers = await setup_user(async_client, "random@normal.com")

    b_id = await setup_building(async_client, super_headers, is_public=False)

    list_resp = await async_client.get(f"/api/v1/buildings/{b_id}/floors", headers=random_user_headers)
    assert list_resp.status_code == 404  # Must be 404 to block enumeration

# ==========================================
# NODES (The Points)
# ==========================================

async def test_node_creation_and_spatial_validation(async_client: AsyncClient):
    """Ensure spatial payloads are strictly validated before hitting PostGIS."""
    _, super_headers = await setup_user(async_client, "admin4@platform.com", role="super_admin")
    b_id = await setup_building(async_client, super_headers)
    f_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/floors", 
        json={"floor_index": 0.0, "floor_name": "G", "scale_ppm": 50.0}, 
        headers=super_headers
    )
    f_id = f_resp.json()["id"]

    # 1. Invalid GeoJSON (Polygon instead of Point)
    bad_payload = {
        "node_type": "destination",
        "geom": {"type": "Polygon", "coordinates": [[[0,0], [1,0], [1,1], [0,1], [0,0]]]}
    }
    bad_resp = await async_client.post(f"/api/v1/floors/{f_id}/nodes", json=bad_payload, headers=super_headers)
    assert bad_resp.status_code == 422

    # 2. Valid GeoJSON
    good_payload = {
        "label": "Reception",
        "node_type": "destination",
        "geom": {"type": "Point", "coordinates": [250.5, 300.0]}
    }
    good_resp = await async_client.post(f"/api/v1/floors/{f_id}/nodes", json=good_payload, headers=super_headers)
    
    assert good_resp.status_code == 201
    assert good_resp.json()["label"] == "Reception"

# ==========================================
# EDGES (The Connections & The Wormhole)
# ==========================================

async def test_edge_creation_and_wormhole_idor(async_client: AsyncClient):
    """CRITICAL: Ensure edges cannot cross tenant boundaries."""
    _, super_headers = await setup_user(async_client, "admin5@platform.com", role="super_admin")
    
    # 1. Setup Building A, Floor A, Node A1, Node A2
    b_a_id = await setup_building(async_client, super_headers, name="Building A")
    f_a_id = (await async_client.post(f"/api/v1/buildings/{b_a_id}/floors", json={"floor_index": 0.0, "floor_name": "G", "scale_ppm": 50.0}, headers=super_headers)).json()["id"]
    n_a1_id = (await async_client.post(f"/api/v1/floors/{f_a_id}/nodes", json={"node_type": "waypoint", "geom": {"type": "Point", "coordinates": [0,0]}}, headers=super_headers)).json()["id"]
    n_a2_id = (await async_client.post(f"/api/v1/floors/{f_a_id}/nodes", json={"node_type": "waypoint", "geom": {"type": "Point", "coordinates": [10,10]}}, headers=super_headers)).json()["id"]

    # 2. Setup Building B, Floor B, Node B1
    b_b_id = await setup_building(async_client, super_headers, name="Building B")
    f_b_id = (await async_client.post(f"/api/v1/buildings/{b_b_id}/floors", json={"floor_index": 0.0, "floor_name": "G", "scale_ppm": 50.0}, headers=super_headers)).json()["id"]
    n_b1_id = (await async_client.post(f"/api/v1/floors/{f_b_id}/nodes", json={"node_type": "waypoint", "geom": {"type": "Point", "coordinates": [0,0]}}, headers=super_headers)).json()["id"]

   # 3. Assign a local admin strictly to Building A
    _, local_a_headers = await setup_user(async_client, "local_admin@building-a.com")
    await async_client.post(f"/api/v1/buildings/{b_a_id}/staff", json={"email": "local_admin@building-a.com", "role": "admin"}, headers=super_headers)
    
    # 4. Success Case: Local Admin connects Node A1 to Node A2
    valid_edge = {
        "source_node_id": n_a1_id,
        "target_node_id": n_a2_id,
        "weight": 15.5,
        "path_type": "flat"
    }
    valid_resp = await async_client.post("/api/v1/edges", json=valid_edge, headers=local_a_headers)
    assert valid_resp.status_code == 201

    # 5. Exploit Case: Local Admin tries to connect Node A1 to Node B1 (The Wormhole)
    wormhole_edge = {
        "source_node_id": n_a1_id,
        "target_node_id": n_b1_id,
        "weight": 10.0,
        "path_type": "flat"
    }
    wormhole_resp = await async_client.post("/api/v1/edges", json=wormhole_edge, headers=local_a_headers)
    
    # Must block the cross-building connection
    assert wormhole_resp.status_code == 400
    assert "different building" in wormhole_resp.json()["message"].lower()
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient

from src.core.security import create_access_token

pytestmark = pytest.mark.asyncio

# ==========================================
# TEST HELPERS
# ==========================================

async def setup_user(async_client: AsyncClient, email: str, role: str = "normal_user") -> tuple[int, dict]:
    reg_resp = await async_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "password123", "full_name": email.split("@")[0]}
    )
    if reg_resp.status_code != 201:
        raise RuntimeError(f"Failed to register user {email}: {reg_resp.status_code} - {reg_resp.text}")
        
    user_id = reg_resp.json()["id"]
    token = create_access_token(subject=str(user_id), role=role)
    headers = {"Authorization": f"Bearer {token}"}
    return user_id, headers

async def setup_spatial_chain(async_client: AsyncClient, headers: dict, b_name: str) -> tuple[int, int, int]:
    """Scaffolds a Building -> Floor -> Node chain to attach a shop to."""
    b_resp = await async_client.post("/api/v1/buildings", json={"name": b_name, "is_public": False}, headers=headers)
    b_id = b_resp.json()["id"]
    
    f_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/floors", 
        json={"floor_index": 0.0, "floor_name": "G", "scale_ppm": 50.0}, 
        headers=headers
    )
    f_id = f_resp.json()["id"]
    
    n_resp = await async_client.post(
        f"/api/v1/floors/{f_id}/nodes", 
        json={"node_type": "destination", "geom": {"type": "Point", "coordinates": [10, 10]}}, 
        headers=headers
    )
    n_id = n_resp.json()["id"]
    
    return b_id, f_id, n_id

# ==========================================
# 1. SPATIAL INTEGRITY & CREATION
# ==========================================

async def test_shop_creation_and_spatial_integrity(async_client: AsyncClient):
    """Ensure a shop cannot be linked to a node in a different building."""
    _, super_headers = await setup_user(async_client, "admin1@business-test.com", role="super_admin")
    
    b1_id, _, n1_id = await setup_spatial_chain(async_client, super_headers, "Building One")
    b2_id, _, n2_id = await setup_spatial_chain(async_client, super_headers, "Building Two")
    
    # Valid Creation
    valid_payload = {"name": "Coffee Shop", "category": "Cafe", "node_id": n1_id}
    resp1 = await async_client.post(f"/api/v1/buildings/{b1_id}/shops", json=valid_payload, headers=super_headers)
    assert resp1.status_code == 201
    
    # Spatial Bleed Attempt (Building 1 Shop attached to Building 2 Node)
    invalid_payload = {"name": "Hacked Shop", "node_id": n2_id}
    resp2 = await async_client.post(f"/api/v1/buildings/{b1_id}/shops", json=invalid_payload, headers=super_headers)
    
    assert resp2.status_code == 400
    assert "spatial violation" in resp2.json()["message"].lower()

# ==========================================
# 2. TWO-TIER RBAC & VISIBILITY
# ==========================================

async def test_two_tier_rbac_and_owner_manager_gap(async_client: AsyncClient):
    """Test ADR-023 visibility, Shop Manager rights, and Shop Owner rights."""
    _, super_headers = await setup_user(async_client, "admin2@business-test.com", role="super_admin")
    b_id, _, n_id = await setup_spatial_chain(async_client, super_headers, "Private Mall")
    
    shop_resp = await async_client.post(
        f"/api/v1/buildings/{b_id}/shops", 
        json={"name": "Tech Store", "node_id": n_id}, 
        headers=super_headers
    )
    shop_id = shop_resp.json()["id"]

    # 1. Zero-Knowledge Visibility
    _, random_headers = await setup_user(async_client, "random@nobody.com")
    get_resp = await async_client.get(f"/api/v1/shops/{shop_id}", headers=random_headers)
    assert get_resp.status_code == 404

    # 2. Super Admin assigns random user as a "manager"
    await async_client.post(
        f"/api/v1/shops/{shop_id}/staff", 
        json={"email": "random@nobody.com", "role": "manager"}, 
        headers=super_headers
    )
    
    # 3. Manager can now view the shop and mutate hours
    assert (await async_client.get(f"/api/v1/shops/{shop_id}", headers=random_headers)).status_code == 200
    hour_resp = await async_client.post(
        f"/api/v1/shops/{shop_id}/hours", 
        json={"day_of_week": 1, "open_time": "09:00", "close_time": "17:00"}, 
        headers=random_headers
    )
    assert hour_resp.status_code == 201

    # 4. Manager tries to invite staff (The Gap - Must Fail)
    _, new_staff_headers = await setup_user(async_client, "new_staff@store.com")
    invite_resp = await async_client.post(
        f"/api/v1/shops/{shop_id}/staff", 
        json={"email": "new_staff@store.com", "role": "staff"}, 
        headers=random_headers
    )
    assert invite_resp.status_code == 403

    # 5. Super Admin assigns someone as "owner"
    _, owner_headers = await setup_user(async_client, "owner@store.com")
    await async_client.post(
        f"/api/v1/shops/{shop_id}/staff", 
        json={"email": "owner@store.com", "role": "owner"}, 
        headers=super_headers
    )
    
    # 6. Owner invites staff (Success)
    owner_invite_resp = await async_client.post(
        f"/api/v1/shops/{shop_id}/staff", 
        json={"email": "new_staff@store.com", "role": "staff"}, 
        headers=owner_headers
    )
    assert owner_invite_resp.status_code == 201

# ==========================================
# 3. CONSTRAINTS & EDGE CASES (500 Protection)
# ==========================================

async def test_duplicate_hours_and_staff(async_client: AsyncClient):
    """Ensure duplicate hours and double staff assignments return 400, not 500."""
    _, super_headers = await setup_user(async_client, "admin3@business-test.com", role="super_admin")
    b_id, _, n_id = await setup_spatial_chain(async_client, super_headers, "Constraint Mall")
    
    shop_id = (await async_client.post(f"/api/v1/buildings/{b_id}/shops", json={"name": "Shop", "node_id": n_id}, headers=super_headers)).json()["id"]
    
    # 1. Duplicate Hours
    hour_payload = {"day_of_week": 2, "open_time": "08:00", "close_time": "12:00"}
    await async_client.post(f"/api/v1/shops/{shop_id}/hours", json=hour_payload, headers=super_headers)
    duplicate_hour_resp = await async_client.post(f"/api/v1/shops/{shop_id}/hours", json=hour_payload, headers=super_headers)
    assert duplicate_hour_resp.status_code == 400
    
    # 2. Ghost User Staff Invite
    ghost_resp = await async_client.post(f"/api/v1/shops/{shop_id}/staff", json={"email": "ghost@nowhere.com", "role": "staff"}, headers=super_headers)
    assert ghost_resp.status_code == 404
    
    # 3. Double Staff Assignment
    await setup_user(async_client, "staff1@shop.com")
    
    # DEBUG: Catch the first request's response
    first_resp = await async_client.post(f"/api/v1/shops/{shop_id}/staff", json={"email": "staff1@shop.com", "role": "staff"}, headers=super_headers)
    if first_resp.status_code != 201:
        raise RuntimeError(f"First assignment failed! Status: {first_resp.status_code}, Body: {first_resp.text}")
        
    # DEBUG: Catch the second request's response
    double_staff_resp = await async_client.post(f"/api/v1/shops/{shop_id}/staff", json={"email": "staff1@shop.com", "role": "manager"}, headers=super_headers)
    if double_staff_resp.status_code != 400:
        raise RuntimeError(f"Double assignment gave wrong status! Status: {double_staff_resp.status_code}, Body: {double_staff_resp.text}")
        
    assert double_staff_resp.status_code == 400
    
# ==========================================
# 4. PYDANTIC VALIDATIONS & PROMOTIONS
# ==========================================

async def test_pydantic_logic_and_promotion_filtering(async_client: AsyncClient):
    """Test logical payload validation and active promotion date filtering."""
    _, super_headers = await setup_user(async_client, "admin4@business-test.com", role="super_admin")
    b_id, _, n_id = await setup_spatial_chain(async_client, super_headers, "Promo Mall")
    shop_id = (await async_client.post(f"/api/v1/buildings/{b_id}/shops", json={"name": "Promo Shop", "node_id": n_id}, headers=super_headers)).json()["id"]

    now = datetime.now(timezone.utc)
    
    # 1. Pydantic Exception Consistency (is_closed=True but times provided)
    bad_exception = {
        "exception_date": now.strftime("%Y-%m-%d"),
        "is_closed": True,
        "open_time": "10:00",
        "close_time": "14:00"
    }
    assert (await async_client.post(f"/api/v1/shops/{shop_id}/exceptions", json=bad_exception, headers=super_headers)).status_code == 422

    # 2. Pydantic Time Travel (end_time < start_time)
    bad_promo = {
        "title": "Bad Promo",
        "start_time": now.isoformat(),
        "end_time": (now - timedelta(days=1)).isoformat()
    }
    assert (await async_client.post(f"/api/v1/shops/{shop_id}/promotions", json=bad_promo, headers=super_headers)).status_code == 422

    # 3. Filter Testing: Insert Past, Current, and Future promos
    past_promo = {"title": "Past", "start_time": (now - timedelta(days=5)).isoformat(), "end_time": (now - timedelta(days=2)).isoformat()}
    curr_promo = {"title": "Current", "start_time": (now - timedelta(days=1)).isoformat(), "end_time": (now + timedelta(days=2)).isoformat()}
    future_promo = {"title": "Future", "start_time": (now + timedelta(days=2)).isoformat(), "end_time": (now + timedelta(days=5)).isoformat()}
    
    await async_client.post(f"/api/v1/shops/{shop_id}/promotions", json=past_promo, headers=super_headers)
    await async_client.post(f"/api/v1/shops/{shop_id}/promotions", json=curr_promo, headers=super_headers)
    await async_client.post(f"/api/v1/shops/{shop_id}/promotions", json=future_promo, headers=super_headers)

    # 4. Fetch Active Promos
    active_resp = await async_client.get(f"/api/v1/shops/{shop_id}/promotions/active", headers=super_headers)
    active_promos = active_resp.json()
    
    assert len(active_promos) == 1
    assert active_promos[0]["title"] == "Current"
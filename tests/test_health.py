async def test_health_ok_when_db_reachable(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "db": "ok"}


async def test_health_503_when_db_unreachable(broken_client):
    resp = await broken_client.get("/health")
    assert resp.status_code == 503
    assert resp.json() == {"status": "degraded", "db": "error"}

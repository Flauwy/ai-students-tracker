import pytest


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_lti_launch_invalid_signature(client):
    resp = await client.post("/lti/launch", data={
        "oauth_consumer_key": "wrong-key",
        "user_id": "1",
        "roles": "Learner",
    })
    assert resp.status_code == 403

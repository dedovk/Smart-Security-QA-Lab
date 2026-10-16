import httpx
import pytest


@pytest.fixture
def api_client():
    with httpx.Client(
        base_url="http://127.0.0.1:8000",
        timeout=5.0,
    ) as client:
        yield client


@pytest.fixture
def created_device(api_client):
    payload = {
        "name": "Pytest Sensor",
        "type": "door",
        "battery": 90,
    }

    response = api_client.post("/devices", json=payload)
    assert response.status_code == 201, response.text

    device = response.json()
    device_id = device["id"]

    try:
        yield device
    finally:
        response = api_client.delete(f"/devices/{device_id}")
        assert response.status_code == 204, response.text
        assert response.content == b""

        response = api_client.get(f"/devices/{device_id}")
        assert response.status_code == 404, response.text
        assert response.json() == {"detail": "Device not found"}


@pytest.fixture
def device_factory(api_client):
    device_ids = []

    def create_device(payload):
        response = api_client.post("/devices", json=payload)
        assert response.status_code == 201, response.text

        device = response.json()
        device_id = device["id"]
        device_ids.append(device_id)

        return device
    yield create_device

    for device_id in device_ids:
        response = api_client.delete(f"/devices/{device_id}")
        assert response.status_code in (204, 404), response.text

        if response.status_code == 204:
            assert response.content == b""

        response = api_client.get(f"/devices/{device_id}")
        assert response.status_code == 404, response.text
        assert response.json() == {"detail": "Device not found"}

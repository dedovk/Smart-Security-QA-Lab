import pytest


@pytest.mark.parametrize("payload, error_field", [
    ({"name": "Test Sensor", "type": "door", "battery": "90"}, "battery"),
    ({"name": "Test Sensor", "type": "door", "battery": True}, "battery"),
    ({"name": "            ", "type": "door", "battery": 100}, "name"),
    ({"type": "door", "battery": 90}, "name"),
    ({"name": "Test Sensor", "type": "door",
     "battery": 90, "unexpected": True}, "unexpected"),
])
def test_validation(api_client, payload, error_field):
    response = api_client.post("/devices", json=payload)
    assert response.status_code == 422, response.text

    errors = response.json()["detail"]
    assert isinstance(errors, list)
    assert errors
    assert any(
        error["loc"] == ["body", error_field]
        for error in errors
    )


@pytest.mark.parametrize("name, expected_status", [
    ("an", 422),
    ("a" * 31, 422),
    ("abc", 201),
    ("a" * 30, 201),
])
def test_name_boundaries(api_client, name, expected_status):
    payload = {
        "name": name,
        "type": "door",
        "battery": 90,
    }

    response = api_client.post("/devices", json=payload)
    device_id = None

    try:
        if response.status_code == 201:
            device_id = response.json()["id"]

        assert response.status_code == expected_status, response.text

        if expected_status == 201:
            device = response.json()

            assert isinstance(device_id, str)
            assert device_id
            assert device == {
                **payload,
                "id": device_id,
                "armed": False,
            }
        else:
            errors = response.json()["detail"]

            assert isinstance(errors, list)
            assert errors
            assert any(
                error["loc"] == ["body", "name"]
                for error in errors
            )
    finally:
        if device_id is not None:
            cleanup = api_client.delete(f"/devices/{device_id}")
            assert cleanup.status_code == 204, cleanup.text
            assert cleanup.content == b""

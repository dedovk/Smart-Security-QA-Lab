import pytest


@pytest.mark.parametrize(
    "battery, expected_status",
    [
        (-1, 422),
        (0, 201),
        (1, 201),
        (99, 201),
        (100, 201),
        (101, 422),
    ],
)
def test_battery_boundaries(api_client, battery, expected_status):
    payload = {
        "name": "Boundary Sensor",
        "type": "door",
        "battery": battery,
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
                error["loc"] == ["body", "battery"]
                for error in errors
            )
    finally:
        if device_id is not None:
            cleanup = api_client.delete(f"/devices/{device_id}")
            assert cleanup.status_code == 204, cleanup.text
            assert cleanup.content == b""

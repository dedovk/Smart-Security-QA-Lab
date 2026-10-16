import pytest


def test_created_device_can_be_read(api_client, created_device):
    device_id = created_device["id"]

    assert isinstance(device_id, str)
    assert device_id

    expected = {
        "id": device_id,
        "name": "Pytest Sensor",
        "type": "door",
        "battery": 90,
        "armed": False,
    }

    assert created_device == expected

    response = api_client.get(f"/devices/{device_id}")

    assert response.status_code == 200, response.text
    assert response.json() == expected


def test_device_can_be_armed(api_client, created_device):
    device_id = created_device["id"]
    expected = {**created_device, "armed": True}

    response = api_client.post(f"/devices/{device_id}/arm")

    assert response.status_code == 200, response.text
    assert response.json() == expected

    response = api_client.get(f"/devices/{device_id}")

    assert response.status_code == 200, response.text
    assert response.json() == expected


def test_armed_device_can_be_disarmed(api_client, created_device):
    device_id = created_device["id"]
    expected_armed = {**created_device, "armed": True}
    expected_disarmed = {**created_device, "armed": False}

    response = api_client.post(f"/devices/{device_id}/arm")
    assert response.status_code == 200, response.text
    assert response.json() == expected_armed

    response = api_client.post(f"/devices/{device_id}/disarm")
    assert response.status_code == 200, response.text
    assert response.json() == expected_disarmed

    response = api_client.get(f"/devices/{device_id}")
    assert response.status_code == 200, response.text
    assert response.json() == expected_disarmed


def test_arming_one_device_does_not_change_others(api_client, device_factory):
    device1 = device_factory({
        "name": "First sensor",
        "type": "door",
        "battery": 80,
    })
    device2 = device_factory({
        "name": "Second sensor",
        "type": "motion",
        "battery": 70,
    })

    response = api_client.post(f"/devices/{device1['id']}/arm")

    assert response.status_code == 200, response.text
    assert response.json()["armed"] is True

    first_after = api_client.get(f"/devices/{device1['id']}")
    second_after = api_client.get(f"/devices/{device2['id']}")

    assert first_after.json()["armed"] is True
    assert second_after.json()["armed"] is False


def test_device_list_contains_created_device_without_mongodb_id(
    api_client,
    created_device,
):
    response = api_client.get("/devices")

    assert response.status_code == 200, response.text

    devices = response.json()
    assert isinstance(devices, list)

    matches = [
        device
        for device in devices
        if device["id"] == created_device["id"]
    ]
    assert len(matches) == 1

    for device in devices:
        assert "_id" not in device


@pytest.mark.parametrize("action, expected_armed", [
    ("arm", True),
    ("disarm", False),
])
def test_repeating_state_command_keeps_expected_state(
    api_client,
    created_device,
    action,
    expected_armed,
):
    device_id = created_device["id"]

    for _ in range(2):
        response = api_client.post(f"/devices/{device_id}/{action}")

        assert response.status_code == 200, response.text
        assert response.json()["armed"] is expected_armed

    response = api_client.get(f"/devices/{device_id}")

    assert response.status_code == 200, response.text
    assert response.json()["armed"] is expected_armed


def test_security_site_provisioning_workflow(api_client, device_factory):
    door_sensor = device_factory({
        "name": "Main Entrance",
        "type": "door",
        "battery": 80,
    })
    motion_sensor = device_factory({
        "name": "Hallway Motion",
        "type": "motion",
        "battery": 65,
    })

    door_id = door_sensor["id"]
    motion_id = motion_sensor["id"]

    response = api_client.get("/devices")
    assert response.status_code == 200, response.text

    devices = response.json()
    site_devices = [
        device for device in devices
        if device["id"] in {door_id, motion_id}
    ]

    assert len(site_devices) == 2
    assert all("_id" not in device for device in site_devices)

    invalid_response = api_client.post(
        "/devices",
        json={
            "name": "Garage Sensor",
            "type": "motion",
            "battery": 101,
        },
    )
    assert invalid_response.status_code == 422

    response = api_client.get("/devices")
    assert response.status_code == 200, response.text

    devices = response.json()
    site_ids = {
        device["id"]
        for device in devices
        if device["id"] in {door_id, motion_id}
    }
    assert site_ids == {door_id, motion_id}

    response = api_client.post(f"/devices/{door_id}/arm")
    assert response.status_code == 200, response.text
    assert response.json()["armed"] is True

    response = api_client.get(f"/devices/{motion_id}")
    assert response.status_code == 200, response.text
    assert response.json()["armed"] is False

    response = api_client.delete(f"/devices/{door_id}")
    assert response.status_code == 204
    assert response.content == b""

    response = api_client.get(f"/devices/{door_id}")
    assert response.status_code == 404

    response = api_client.get(f"/devices/{motion_id}")
    assert response.status_code == 200, response.text
    assert response.json()["armed"] is False

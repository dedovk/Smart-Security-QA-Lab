import pytest

UNKNOWN_ID = "00000000-000-0000-000000000000"


@pytest.mark.parametrize("method, path", [
    ("GET", f"/devices/{UNKNOWN_ID}"),
    ("DELETE", f"/devices/{UNKNOWN_ID}"),
    ("POST", f"/devices/{UNKNOWN_ID}/arm"),
    ("POST", f"/devices/{UNKNOWN_ID}/disarm"),
])
def test_unknown_device_returns_404(api_client, method, path):
    response = api_client.request(method, path)

    assert response.status_code == 404, response.text
    assert response.json() == {"detail": "Device not found"}

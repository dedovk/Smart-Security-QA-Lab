import httpx


def test_health_returns_ok():
    response = httpx.get(
        "http://127.0.0.1:8000/health",
        timeout=5.0,
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_unknown_route_uses_error_body(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["status"] == 404
    assert body["error"] == "NOT_FOUND"
    assert "message" in body
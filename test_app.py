from app import app


def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_add_and_list_note():
    client = app.test_client()
    created = client.post("/notes", json={"text": "test notu"})
    assert created.status_code == 201
    listed = client.get("/notes")
    assert any(n["text"] == "test notu" for n in listed.get_json())


def test_empty_note_rejected():
    client = app.test_client()
    response = client.post("/notes", json={"text": ""})
    assert response.status_code == 400


def test_error_endpoint():
    client = app.test_client()
    assert client.get("/error").status_code == 500


def test_metrics_endpoint():
    client = app.test_client()
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"http_requests_total" in response.data
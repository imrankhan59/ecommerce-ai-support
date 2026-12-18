def test_readiness_database_available(client, monkeypatch):
    monkeypatch.setattr(
        "backend.app.api.v1.health.check_database_connection",
        lambda: True,
    )

    response = client.get("/api/v1/ready")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ready",
        "database": "available",
    }


def test_readiness_database_unavailable(client, monkeypatch):
    monkeypatch.setattr(
        "backend.app.api.v1.health.check_database_connection",
        lambda: False,
    )

    response = client.get("/api/v1/ready")

    assert response.status_code == 503

    assert response.json() == {
        "status": "not_ready",
        "database": "unavailable",
    }


def test_liveness_independent_of_database(client, monkeypatch):
    def fail_if_called():
        raise AssertionError(
            "Liveness must not check the database"
        )

    monkeypatch.setattr(
        "backend.app.api.v1.health.check_database_connection",
        fail_if_called,
    )

    response = client.get("/api/v1/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
    }
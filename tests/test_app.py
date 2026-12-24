import pytest

from app.main import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "APP_VERSION": "test-1.2.3"})
    return app.test_client()


def test_health_reports_application_health_and_version(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json == {"status": "healthy", "version": "test-1.2.3"}


def test_facility_data_and_summary_are_consistent(client):
    response = client.get("/api/facilities")

    assert response.status_code == 200
    assert [facility["name"] for facility in response.json["facilities"]] == [
        "Coimbatore Solar Park",
        "Madurai Solar Park",
        "Tirunelveli Solar Park",
    ]
    assert response.json["summary"] == {
        "total_facilities": 3,
        "total_generation_kw": 690,
        "facilities_offline": 1,
    }


def test_dashboard_shows_application_metadata_separately(client):
    response = client.get("/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Application healthy" in page
    assert "vtest-1.2.3" in page
    assert "Facility status" in page


def test_controlled_failure_returns_503_and_request_id():
    app = create_app({"TESTING": True, "SIMULATE_FAILURE": True})
    response = app.test_client().get("/health", headers={"X-Request-ID": "incident-test"})

    assert response.status_code == 503
    assert response.json["status"] == "unhealthy"
    assert response.headers["X-Request-ID"] == "incident-test"

def test_metrics_endpoint_exposes_prometheus_metrics(client):
    client.get("/health")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert b"greengrid_http_requests_total" in response.data
    assert b"greengrid_http_request_duration_seconds" in response.data
    assert b"greengrid_application_up" in response.data

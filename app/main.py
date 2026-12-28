import logging
import os
import time
from uuid import uuid4

from flask import Flask, Response, g, jsonify, render_template, request
from prometheus_client import Counter, Gauge, Histogram, CONTENT_TYPE_LATEST, generate_latest


REQUEST_COUNT = Counter(
    "greengrid_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "greengrid_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)

APP_UP = Gauge(
    "greengrid_application_up",
    "Application health: 1 healthy, 0 unhealthy",
)

APP_UP.set(1)

FACILITIES = (
    {"name": "Coimbatore Solar Park", "generation_kw": 480, "target_kw": 500, "status": "Operational"},
    {"name": "Madurai Solar Park", "generation_kw": 210, "target_kw": 350, "status": "Warning"},
    {"name": "Tirunelveli Solar Park", "generation_kw": 0, "target_kw": 400, "status": "Offline"},
)


def _as_bool(value):
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _facility_payload():
    facilities = [dict(facility) for facility in FACILITIES]
    return {
        "facilities": facilities,
        "summary": {
            "total_facilities": len(facilities),
            "total_generation_kw": sum(f["generation_kw"] for f in facilities),
            "facilities_offline": sum(f["status"] == "Offline" for f in facilities),
        },
    }


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        APP_VERSION=os.getenv("APP_VERSION", "1.0.0"),
        SIMULATE_FAILURE=_as_bool(os.getenv("SIMULATE_FAILURE", "false")),
    )
    if config:
        app.config.update(config)

    logging.basicConfig(level=logging.INFO)

    @app.before_request
    def start_request():
        g.request_id = request.headers.get("X-Request-ID") or uuid4().hex
        g.request_start_time = time.perf_counter()

        if app.config["SIMULATE_FAILURE"] and request.path != "/metrics":
            app.logger.error(
                "simulated_failure request_id=%s method=%s path=%s",
                g.request_id,
                request.method,
                request.path,
            )
            return jsonify({"status": "unhealthy", "request_id": g.request_id}), 503

    @app.after_request
    def finish_request(response):
        request_id = getattr(g, "request_id", uuid4().hex)

        if request.path != "/metrics":
            endpoint = request.url_rule.rule if request.url_rule else "unmatched"
            duration = time.perf_counter() - getattr(
                g, "request_start_time", time.perf_counter()
            )

            REQUEST_COUNT.labels(
                request.method, endpoint, str(response.status_code)
            ).inc()

            REQUEST_LATENCY.labels(request.method, endpoint).observe(duration)

            if response.status_code >= 500:
                APP_UP.set(0)
            elif response.status_code < 400:
                APP_UP.set(1)

        response.headers["X-Request-ID"] = request_id

        app.logger.info(
            "request_id=%s method=%s path=%s status=%s",
            request_id,
            request.method,
            request.path,
            response.status_code,
        )
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

    @app.get("/")
    def dashboard():
        payload = _facility_payload()
        return render_template(
            "index.html",
            facilities=payload["facilities"],
            summary=payload["summary"],
            app_version=app.config["APP_VERSION"],
        )

    @app.get("/health")
    def health():
        return jsonify({"status": "healthy", "version": app.config["APP_VERSION"]})

    @app.get("/version")
    def version():
        return jsonify({"version": app.config["APP_VERSION"]})

    @app.get("/api/facilities")
    def facilities():
        payload = _facility_payload()
        payload["version"] = app.config["APP_VERSION"]
        return jsonify(payload)

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")))

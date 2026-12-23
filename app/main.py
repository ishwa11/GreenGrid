import logging
import os
from uuid import uuid4

from flask import Flask, g, jsonify, render_template, request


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
            "total_generation_kw": sum(facility["generation_kw"] for facility in facilities),
            "facilities_offline": sum(facility["status"] == "Offline" for facility in facilities),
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
        if app.config["SIMULATE_FAILURE"]:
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
        response.headers["X-Request-ID"] = request_id
        app.logger.info(
            "request_id=%s method=%s path=%s status=%s",
            request_id,
            request.method,
            request.path,
            response.status_code,
        )
        return response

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
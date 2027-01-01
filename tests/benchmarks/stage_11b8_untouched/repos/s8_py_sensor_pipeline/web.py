"""Flask blueprint exposing sensor ingestion endpoints."""

from flask import Blueprint, jsonify

from ingest import ingest_batch

sensor_bp = Blueprint("sensor", __name__, url_prefix="/sensor")


@sensor_bp.get("/health")
def sensor_health() -> tuple[object, int]:
    return jsonify({"status": "ok"}), 200


@sensor_bp.post("/calibrate")
def run_calibration() -> tuple[object, int]:
    return jsonify({"values": ingest_batch([20.0, 21.5], 0.5)}), 200

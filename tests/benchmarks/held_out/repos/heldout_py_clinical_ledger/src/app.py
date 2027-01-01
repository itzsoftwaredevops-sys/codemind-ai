"""Flask HTTP API entrypoint for the clinical ledger."""

from flask import Flask, jsonify, request

from src.models import Patient
from src.services.triage import assign_priority
from src.utils.safe_runner import verify_checksum_safe

app = Flask(__name__)


@app.get("/patients")
def list_patients():
    """List placeholder patient projection metadata."""
    return jsonify({"model": Patient.__tablename__, "patients": []})


@app.post("/triage/evaluate")
def evaluate_triage():
    """Evaluate dosage risk tier for a submitted patient payload."""
    body = request.get_json(silent=True) or {}
    result = assign_priority(
        int(body.get("age_years", 30)),
        float(body.get("weight_kg", 70.0)),
        int(body.get("renal_grade", 0)),
        bool(body.get("hepatic_flag", False)),
    )
    return jsonify(result)


@app.get("/checksum/<string:name>")
def check_file(name: str):
    """Return SHA-256 verification wrapper output."""
    return jsonify({"checksum": verify_checksum_safe(name)})

"""Flask blueprint for commuter transit delay notices."""

from flask import Blueprint, jsonify
from notifier import DelayFormatter

transit_bp = Blueprint("transit", __name__, url_prefix="/transit")
FORMATTER = DelayFormatter()


@transit_bp.get("/delays")
def get_delays() -> tuple[object, int]:
    return jsonify({"message": FORMATTER.format_delay("Line-2", 14)}), 200


@transit_bp.post("/ack")
def acknowledge_delay() -> tuple[object, int]:
    return jsonify({"acknowledged": True}), 200

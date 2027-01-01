"""FastAPI entrypoint for irrigation controller."""

from fastapi import FastAPI
from irrigation.models import Plot
from irrigation.schedule import compute_daily_liters

irrigation_app = FastAPI(title="Farm Irrigation")


@irrigation_app.get(
    "/irrigation/plots",
    summary="List monitored crop plots",
)
async def list_plots() -> dict[str, object]:
    return {"table": Plot.__tablename__, "plots": []}


@irrigation_app.post("/irrigation/budget")
def estimate_budget(moisture_pct: float, hectares: float) -> dict[str, float]:
    return {"liters": compute_daily_liters(moisture_pct, hectares)}

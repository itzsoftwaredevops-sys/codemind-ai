from app.routers.orders import get_order_total
from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def bootstrap() -> float:
    return get_order_total([10.0, 20.0])

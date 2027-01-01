"""FastAPI circulation endpoints."""

from fastapi import APIRouter

from catalog.models import Book
from catalog.policies import calculate_overdue_fine, can_renew_loan

circulation_router = APIRouter(prefix="/circulation")


@circulation_router.get("/books")
def list_catalog_books() -> dict[str, object]:
    return {"table": Book.__tablename__, "books": []}


@circulation_router.post("/fines/estimate")
def estimate_fine(days_late: int, member_tier: str = "STANDARD") -> dict[str, float]:
    return {"fine_usd": calculate_overdue_fine(days_late, member_tier, False)}


@circulation_router.get("/loans/renewable")
def check_renewal(active_holds: int, renewals_used: int) -> dict[str, bool]:
    return {"renewable": can_renew_loan(active_holds, renewals_used, False)}

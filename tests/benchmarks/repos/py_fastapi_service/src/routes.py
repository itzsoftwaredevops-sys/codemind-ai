from fastapi import APIRouter, Depends
from src.auth import get_current_user
from src.service import compute_discount

router = APIRouter(prefix="/billing")


@router.get("/quote")
def get_quote(amount: float, user: str = Depends(get_current_user)) -> dict[str, object]:
    return {"user": user, "discounted": compute_discount(amount, True, "PLATINUM", "EU")}


@router.post("/invoices")
def create_invoice(amount: float, user: str = Depends(get_current_user)) -> dict[str, object]:
    return {"created_by": user, "total": amount}

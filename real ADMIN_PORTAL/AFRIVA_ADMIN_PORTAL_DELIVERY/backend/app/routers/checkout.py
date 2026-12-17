from typing import Optional

from fastapi import APIRouter, Depends, Header, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.orders import CheckoutSummaryOut, OrderOut, PlaceOrderIn
from app.services import checkout_service as svc

router = APIRouter(prefix="/checkout", tags=["Checkout"])


@router.get("/summary", response_model=CheckoutSummaryOut,
            summary="Validated checkout summary (cart, address, totals, payment methods, issues)")
def checkout_summary(address_id: Optional[int] = Query(None), shipping_method: Optional[str] = Query(None),
                     user=Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.summary(db, user.id, address_id, shipping_method)


@router.post("/place-order", response_model=OrderOut, status_code=status.HTTP_201_CREATED,
             summary="Create an order from the cart (totals always computed on the server)",
             responses={200: {"description": "Idempotent replay: an order already exists for this Idempotency-Key"},
                        409: {"description": "Stock / availability problem; body lists the issues"}})
def place_order(data: PlaceOrderIn, response: Response,
                idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key", min_length=8, max_length=80,
                                                        description="Unique value per checkout attempt; "
                                                                    "re-sending it never creates a second order"),
                user=Depends(get_current_user), db: Session = Depends(get_db)):
    order, created = svc.place_order(db, user.id, data, idempotency_key)
    if not created:
        response.status_code = status.HTTP_200_OK
    return order

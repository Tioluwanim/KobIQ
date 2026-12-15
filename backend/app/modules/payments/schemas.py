from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.modules.auth.schemas import Request
from app.shared.money import Amount


class PaymentView(BaseModel):
    id: UUID
    order_type: str
    amount: str
    currency: str
    customer_reference: str
    provider_reference: str | None
    status: str
    description: str
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None
    completed_at: datetime | None


class CheckoutView(BaseModel):
    order_id: str
    transaction_reference: str
    redirect_url: str
    status: str


class CreatePaymentRequest(Request):
    amount: Amount
    description: str
    order_type: str = "general"

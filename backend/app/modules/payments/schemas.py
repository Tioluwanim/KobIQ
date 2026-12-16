from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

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
    description: str = Field(min_length=1, max_length=200)
    order_type: str = Field(default="general", min_length=1, max_length=32)


class VirtualAccountRequest(Request):
    bank_code: str
    account_name: str
    first_name: str
    last_name: str
    email: str
    amount: Amount | None = None
    account_type: str = "reserved"
    expiry_in_minutes: int | None = None

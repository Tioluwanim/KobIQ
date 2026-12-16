from pydantic import BaseModel, Field


class BankConnectStartRequest(BaseModel):
    consent_accepted: bool = Field(default=False)
    consent_version: str = Field(default="v1", min_length=1, max_length=32)


class BankConnectStartResponse(BaseModel):
    connection_id: str
    provider: str = "mono"
    widget_enabled: bool
    public_key: str | None = None
    message: str


class BankConnectCompleteRequest(BaseModel):
    connection_id: str
    code: str = Field(min_length=3, max_length=255)  # Mono onSuccess code


class BankAccountView(BaseModel):
    id: str
    institution_name: str | None
    account_name: str | None
    account_number_masked: str | None
    account_type: str | None
    currency: str
    balance_available: str | None
    data_status: str


class BankConnectionView(BaseModel):
    id: str
    provider: str
    status: str
    data_status: str
    consent_status: str
    institution_name: str | None
    provider_account_id: str | None
    failure_reason: str | None = None
    last_sync_at: str | None
    accounts: list[BankAccountView] = []


class BankTransactionView(BaseModel):
    id: str
    provider_transaction_id: str
    amount: str
    currency: str
    direction: str
    narration: str | None
    transaction_at: str
    category: str | None
    source: str


class BankSyncResponse(BaseModel):
    connection_id: str
    status: str
    imported: int = 0
    message: str

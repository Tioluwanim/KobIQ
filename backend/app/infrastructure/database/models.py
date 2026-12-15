"""Model registry for Alembic. Add one import per module as models are introduced."""

from app.infrastructure.database.base import Base
from app.modules.audit import models as audit_models
from app.modules.auth import models as auth_models
from app.modules.bank_connections import models as bank_connection_models
from app.modules.financial_profiles import models as finance_models
from app.modules.intelligence.storage import models as intelligence_models
from app.modules.opportunities import models as opportunity_models
from app.modules.payments import models as payment_models
from app.modules.savings import models as savings_models
from app.modules.users import models as user_models

__all__ = [
    "Base",
    "audit_models",
    "auth_models",
    "bank_connection_models",
    "finance_models",
    "intelligence_models",
    "opportunity_models",
    "payment_models",
    "savings_models",
    "user_models",
]

from datetime import datetime

from app.schemas.common import CamelModel


class PlanOut(CamelModel):
    id: str
    key: str
    name: str
    price_cents: int
    interval: str
    max_concurrent_tasks: int
    max_companies: int


class SubscriptionOut(CamelModel):
    status: str
    plan: PlanOut | None
    current_period_end: datetime | None


class CheckoutRequest(CamelModel):
    plan_key: str


class CheckoutResponse(CamelModel):
    checkout_url: str

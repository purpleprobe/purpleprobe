"""Stripe billing. Plan is a small global catalog seeded at startup; Subscription is the one-per-org
link to Stripe's customer/subscription records (see app/api/routers/billing.py for checkout + webhook).
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import IdMixin, TimestampMixin


class Plan(IdMixin, TimestampMixin, Base):
    __tablename__ = "plans"

    key: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)  # starter|team
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    stripe_price_id: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interval: Mapped[str] = mapped_column(String(10), nullable=False, default="month")
    max_concurrent_tasks: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_companies: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class Subscription(IdMixin, TimestampMixin, Base):
    __tablename__ = "subscriptions"

    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    plan_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="trialing")
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

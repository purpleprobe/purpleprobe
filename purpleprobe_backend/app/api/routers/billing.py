"""Stripe billing. Checkout creates a Checkout Session for the org's subscription; the webhook is the
only thing that actually activates/suspends an org (never trust the client-side redirect alone)."""
import stripe
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, require_role
from app.core.config import get_settings
from app.db.base import AsyncSessionLocal, get_db
from app.db.models.billing import Plan, Subscription
from app.db.models.tenancy import Organization
from app.schemas.billing import CheckoutRequest, CheckoutResponse, PlanOut, SubscriptionOut

router = APIRouter(prefix="/billing", tags=["billing"])
settings = get_settings()
if settings.stripe_secret_key:
    stripe.api_key = settings.stripe_secret_key


def _plan_out(plan: Plan) -> PlanOut:
    return PlanOut(
        id=plan.id, key=plan.key, name=plan.name, price_cents=plan.price_cents, interval=plan.interval,
        max_concurrent_tasks=plan.max_concurrent_tasks, max_companies=plan.max_companies,
    )


@router.get("/plans", response_model=list[PlanOut])
async def list_plans(db: AsyncSession = Depends(get_db)) -> list[PlanOut]:
    plans = (await db.execute(select(Plan))).scalars().all()
    return [_plan_out(p) for p in plans]


@router.get("/subscription", response_model=SubscriptionOut)
async def get_subscription(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> SubscriptionOut:
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == org.id))).scalar_one_or_none()
    if sub is None:
        return SubscriptionOut(status=org.status, plan=None, current_period_end=None)
    plan = await db.get(Plan, sub.plan_id) if sub.plan_id else None
    return SubscriptionOut(status=sub.status, plan=_plan_out(plan) if plan else None, current_period_end=sub.current_period_end)


@router.post("/checkout", response_model=CheckoutResponse, dependencies=[Depends(require_role("owner"))])
async def create_checkout(
    payload: CheckoutRequest, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> CheckoutResponse:
    if not settings.billing_enabled or not settings.stripe_secret_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Billing isn't configured on this server yet")
    plan = (await db.execute(select(Plan).where(Plan.key == payload.plan_key))).scalar_one_or_none()
    if plan is None or not plan.stripe_price_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown plan")

    customer_id = org.stripe_customer_id
    if not customer_id:
        customer = stripe.Customer.create(name=org.name, metadata={"org_id": org.id})
        customer_id = customer["id"]
        org.stripe_customer_id = customer_id
        await db.commit()

    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=customer_id,
        line_items=[{"price": plan.stripe_price_id, "quantity": 1}],
        success_url=f"{settings.frontend_url}/system/settings?billing=success",
        cancel_url=f"{settings.frontend_url}/system/settings?billing=cancelled",
        metadata={"org_id": org.id, "plan_key": plan.key},
    )
    return CheckoutResponse(checkout_url=session["url"])


@router.post("/webhook", include_in_schema=False)
async def stripe_webhook(request: Request) -> dict:
    """No auth dependency on purpose - Stripe calls this directly. Signature verification is the auth."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, settings.stripe_webhook_secret)
    except (ValueError, stripe.error.SignatureVerificationError) as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid webhook signature") from exc

    data = event["data"]["object"]
    async with AsyncSessionLocal() as db:
        if event["type"] in ("customer.subscription.created", "customer.subscription.updated"):
            org_id = (data.get("metadata") or {}).get("org_id")
            if not org_id:
                customer = await _find_org_by_customer(db, data.get("customer"))
                org_id = customer.id if customer else None
            if org_id:
                await _upsert_subscription(db, org_id, data)
        elif event["type"] == "customer.subscription.deleted":
            org_id = (data.get("metadata") or {}).get("org_id")
            if org_id:
                await _mark_canceled(db, org_id)
    return {"received": True}


async def _find_org_by_customer(db: AsyncSession, customer_id: str | None) -> Organization | None:
    if not customer_id:
        return None
    return (await db.execute(select(Organization).where(Organization.stripe_customer_id == customer_id))).scalar_one_or_none()


async def _upsert_subscription(db: AsyncSession, org_id: str, data: dict) -> None:
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == org_id))).scalar_one_or_none()
    if sub is None:
        sub = Subscription(org_id=org_id)
        db.add(sub)
    sub.stripe_subscription_id = data.get("id")
    sub.status = data.get("status", "active")
    org = await db.get(Organization, org_id)
    if org:
        org.status = "active" if sub.status in ("active", "trialing") else sub.status
    await db.commit()


async def _mark_canceled(db: AsyncSession, org_id: str) -> None:
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == org_id))).scalar_one_or_none()
    if sub:
        sub.status = "canceled"
    org = await db.get(Organization, org_id)
    if org:
        org.status = "canceled"
    await db.commit()

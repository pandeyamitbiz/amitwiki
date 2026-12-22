"""RevenueCat webhook: the only path that grants or removes Pro.
Set one webhook per app in RevenueCat: https://api.yourhub.com/hooks/revenuecat/<app_slug>
with the Authorization header value = REVENUECAT_WEBHOOK_SECRET."""
import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException, Request

from ..db import get_pool
from ..settings import settings

router = APIRouter(prefix="/hooks", tags=["hooks"])

STATUS = {
    "INITIAL_PURCHASE": "active", "RENEWAL": "active", "UNCANCELLATION": "active",
    "NON_RENEWING_PURCHASE": "active", "PRODUCT_CHANGE": "active",
    "CANCELLATION": "active",  # still active until it expires
    "BILLING_ISSUE": "grace", "EXPIRATION": "expired",
}


@router.post("/revenuecat/{app_slug}", status_code=204)
async def revenuecat(app_slug: str, request: Request, authorization: str = Header("")):
    if not settings.revenuecat_webhook_secret or not hmac.compare_digest(
            authorization, settings.revenuecat_webhook_secret):
        raise HTTPException(401, "bad webhook secret")
    event = (await request.json()).get("event", {})
    status = STATUS.get(event.get("type"))
    if not status:
        return  # ignore event types we don't track (e.g. TEST)
    if event.get("type") == "CANCELLATION" and event.get("cancel_reason") == "CUSTOMER_SUPPORT":
        status = "refunded"
    exp_ms = event.get("expiration_at_ms")
    expires = datetime.fromtimestamp(exp_ms / 1000, timezone.utc) if exp_ms else None
    await get_pool().execute(
        """insert into entitlements (app_id, subject, product_id, status, expires_at)
           select id, $2, $3, $4, $5 from apps where slug = $1
           on conflict (app_id, subject, product_id)
           do update set status = excluded.status, expires_at = excluded.expires_at, updated_at = now()""",
        app_slug, event.get("app_user_id", ""), event.get("product_id", ""), status, expires)

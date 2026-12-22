"""Who is calling: an app (X-App-Key) or you in the admin (Cloudflare Access JWT)."""
import hashlib
from functools import lru_cache

import jwt
from fastapi import Depends, Header, HTTPException

from .db import get_pool
from .settings import settings


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


async def current_app(x_app_key: str = Header(...)) -> dict:
    """The app key only identifies the app. It is not a secret and grants nothing sensitive."""
    row = await get_pool().fetchrow(
        """select a.id, a.slug from app_keys k join apps a on a.id = k.app_id
           where k.key_hash = $1 and k.revoked_at is null""",
        hash_key(x_app_key),
    )
    if not row:
        raise HTTPException(401, "unknown app key")
    return dict(row)


@lru_cache
def _jwks_client() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"https://{settings.cf_access_team_domain}/cdn-cgi/access/certs")


async def current_admin(cf_access_jwt_assertion: str = Header(None)) -> str:
    """Cloudflare Access puts a signed token on every request that passed its login."""
    if settings.env == "dev" and not settings.cf_access_aud:
        return "dev@localhost"  # local development only
    if not settings.cf_access_aud or not settings.cf_access_team_domain:
        raise HTTPException(503, "admin sign-in is not set up (CF_ACCESS_AUD and CF_ACCESS_TEAM_DOMAIN)")
    if not cf_access_jwt_assertion:
        raise HTTPException(401, "missing Cloudflare Access token")
    try:
        key = _jwks_client().get_signing_key_from_jwt(cf_access_jwt_assertion).key
        claims = jwt.decode(cf_access_jwt_assertion, key, algorithms=["RS256"],
                            audience=settings.cf_access_aud,
                            issuer=f"https://{settings.cf_access_team_domain}")
    except jwt.PyJWTError as e:
        raise HTTPException(401, f"bad Cloudflare Access token: {e}")
    return claims.get("email", "unknown")


AdminUser = Depends(current_admin)
CallingApp = Depends(current_app)

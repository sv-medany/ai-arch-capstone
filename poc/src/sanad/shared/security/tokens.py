"""Stand-in for the Identity Provider: signed tokens that carry a role."""
import base64
import hashlib
import hmac
from dataclasses import dataclass

CUSTOMER, CATEGORY_MANAGER, MARKETING_LEAD = "customer", "category_manager", "marketing_lead"


@dataclass(frozen=True)
class Identity:
    role: str
    id: str


def make_token(identity: Identity, secret: str) -> str:
    who = f"{identity.role}:{identity.id}"
    signature = hmac.new(secret.encode(), who.encode(), hashlib.sha256).digest()
    return f"{who}.{base64.urlsafe_b64encode(signature).decode()}"


def verify_token(token: str, secret: str) -> Identity | None:
    """Returns who is calling, or None if the token was changed."""
    role, _, name = token.partition(".")[0].partition(":")
    identity = Identity(role, name)
    return identity if hmac.compare_digest(token.encode(), make_token(identity, secret).encode()) else None

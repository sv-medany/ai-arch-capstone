"""Stand-in for the Identity Provider: signed customer tokens."""
import base64
import hashlib
import hmac


def make_token(customer_id: str, secret: str) -> str:
    signature = hmac.new(secret.encode(), customer_id.encode(), hashlib.sha256).digest()
    return f"{customer_id}.{base64.urlsafe_b64encode(signature).decode()}"


def verify_token(token: str, secret: str) -> str | None:
    """Returns the customer ID, or None if the token was changed."""
    customer_id = token.partition(".")[0]
    return customer_id if hmac.compare_digest(token.encode(), make_token(customer_id, secret).encode()) else None

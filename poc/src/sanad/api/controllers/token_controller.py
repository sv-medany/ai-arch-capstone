from ..schemas import TokenResponse
from ..tokens import make_token


class TokenController:
    """Demo only: stands in for a real sign-in page."""

    def __init__(self, secret: str):
        self.secret = secret

    def issue(self, customer_id: str) -> TokenResponse:
        return TokenResponse(token=make_token(customer_id, self.secret))

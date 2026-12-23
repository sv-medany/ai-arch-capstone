from fastapi import APIRouter, Request

from ..schemas import TokenResponse

router = APIRouter(tags=["demo sign-in"])


@router.get("/demo-token/{customer_id}")
def demo_token(customer_id: str, request: Request) -> TokenResponse:
    return request.app.state.tokens.issue(customer_id)

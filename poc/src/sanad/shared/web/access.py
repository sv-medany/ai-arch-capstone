"""Runs before a controller: who is calling, are they allowed here, and are they calling too often?"""
from fastapi import APIRouter, Header, HTTPException, Request

from ..config import Settings
from ..security.tokens import Identity, make_token, verify_token


def require(*roles: str):
    def check(request: Request, x_token: str = Header()) -> Identity:
        identity = verify_token(x_token, request.app.state.settings.secret)
        if identity is None:
            raise HTTPException(401, "Please sign in again")
        if identity.role not in roles:
            raise HTTPException(403, "Your role can't do this")
        if not request.app.state.rate_limiter.allow(f"{identity.role}:{identity.id}"):
            raise HTTPException(429, "Too many messages. Please wait a minute")
        return identity
    return check


def demo_sign_in(settings: Settings, *roles: str) -> APIRouter:
    """Demo only: hands out tokens for this service's roles. A real sign-in page would replace it."""
    router = APIRouter(tags=["demo sign-in"])

    @router.get("/demo-token/{role}/{user_id}")
    def demo_token(role: str, user_id: str) -> dict[str, str]:
        if role not in roles:
            raise HTTPException(404, "Unknown role")
        return {"token": make_token(Identity(role, user_id), settings.secret)}
    return router

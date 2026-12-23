"""Checks that run before a controller: who is calling, and are they calling too often?"""
from fastapi import Header, HTTPException, Request

from .tokens import verify_token


def current_customer(request: Request, x_token: str = Header()) -> str:
    customer_id = verify_token(x_token, request.app.state.settings.secret)
    if customer_id is None:
        raise HTTPException(401, "Please sign in again")
    if not request.app.state.rate_limiter.allow(customer_id):
        raise HTTPException(429, "Too many messages. Please wait a minute")
    return customer_id

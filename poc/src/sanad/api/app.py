"""Builds the web application. Run: uvicorn --factory sanad.api.app:create_app"""
from fastapi import FastAPI

from ..bootstrap import build_assistant
from ..config import Settings
from .controllers.chat_controller import ChatController
from .controllers.token_controller import TokenController
from .rate_limit import RateLimiter
from .routes import chat, pages, tokens


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="Sanad")
    app.state.settings = settings
    app.state.rate_limiter = RateLimiter()
    app.state.chat = ChatController(build_assistant(settings))
    app.state.tokens = TokenController(settings.secret)
    for module in (pages, tokens, chat):
        app.include_router(module.router)
    return app

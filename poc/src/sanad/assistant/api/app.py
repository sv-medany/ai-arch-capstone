"""Customer assistant API. Run: uvicorn --factory sanad.assistant.api.app:create_app"""
from fastapi import FastAPI

from ...shared.config import Settings
from ...shared.security.tokens import CUSTOMER
from ...shared.web.access import demo_sign_in
from ...shared.web.rate_limit import RateLimiter
from ..bootstrap import build_assistant
from .controllers.chat_controller import ChatController
from .routes import chat, pages


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="Sanad customer assistant")
    app.state.settings, app.state.rate_limiter = settings, RateLimiter()
    app.state.chat = ChatController(build_assistant(settings))
    for router in (pages.router, demo_sign_in(settings, CUSTOMER), chat.router):
        app.include_router(router)
    return app

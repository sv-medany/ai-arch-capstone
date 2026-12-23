"""Campaign agent API. Run: uvicorn --factory sanad.campaigns.api.app:create_app --port 8001"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ...shared.config import Settings
from ...shared.security.tokens import CATEGORY_MANAGER, MARKETING_LEAD
from ...shared.web.access import demo_sign_in
from ...shared.web.rate_limit import RateLimiter
from ..bootstrap import build_campaigns
from ..domain.rules import NotAllowed
from .controllers.campaign_controller import CampaignController
from .routes import campaigns


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="Sanad campaign agent")
    app.state.settings, app.state.rate_limiter = settings, RateLimiter()
    app.state.campaigns = CampaignController(*build_campaigns(settings))
    for router in (demo_sign_in(settings, CATEGORY_MANAGER, MARKETING_LEAD), campaigns.router):
        app.include_router(router)

    @app.exception_handler(NotAllowed)
    def not_allowed(_request: Request, error: NotAllowed) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=404 if "not found" in str(error) else 409)

    return app

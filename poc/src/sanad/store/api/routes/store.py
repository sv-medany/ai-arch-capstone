from fastapi import APIRouter, Request

from ..schemas import HomeView, PageSettings, ServiceStateView

router = APIRouter(prefix="/api", tags=["shop"])


@router.get("/home")
def home(request: Request, customer: str = "guest") -> HomeView:
    return request.app.state.store.home(customer)


@router.get("/system")
def system(request: Request) -> list[ServiceStateView]:
    return request.app.state.store.system()


@router.get("/settings")
def settings(request: Request) -> PageSettings:
    return request.app.state.store.page_settings()

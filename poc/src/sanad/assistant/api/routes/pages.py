from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

VIEWS = Path(__file__).parents[1] / "views"
router = APIRouter(include_in_schema=False)


@router.get("/")
def chat_page() -> FileResponse:
    return FileResponse(VIEWS / "chat.html")

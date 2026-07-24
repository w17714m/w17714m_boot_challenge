from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parents[3] / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["pages"])


@router.get("/ws-demo", response_class=HTMLResponse)
def ws_demo(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="ws_demo.html",
        context={"request": request},
    )

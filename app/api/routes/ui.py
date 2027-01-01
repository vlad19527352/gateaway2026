from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["ui"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DOCS_DIR = PROJECT_ROOT / "docs"


def read_page(path: Path) -> str:
    if not path.is_file():
        raise HTTPException(
            status_code=500,
            detail=f"Файл страницы не найден: {path}",
        )
    return path.read_text(encoding="utf-8")


@router.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "index.html"))


@router.get("/schema", response_class=HTMLResponse)
async def schema() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "schema.html"))


@router.get("/playground", response_class=HTMLResponse)
async def playground() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "playground.html"))


@router.get("/qa", response_class=HTMLResponse)
async def qa() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "qa.html"))


# Алиасы с .html: оболочка docs/index.html использует относительные src="schema.html"
# и src="playground.html", поэтому те же адреса нужны и на локальном сервере.
@router.get("/schema.html", response_class=HTMLResponse)
async def schema_html() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "schema.html"))


@router.get("/playground.html", response_class=HTMLResponse)
async def playground_html() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "playground.html"))


@router.get("/qa.html", response_class=HTMLResponse)
async def qa_html() -> HTMLResponse:
    return HTMLResponse(read_page(DOCS_DIR / "qa.html"))

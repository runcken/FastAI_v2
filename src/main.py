import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from env_settings import settings
from html_generator import (
    ensure_bucket,
    get_html_from_minio,
    public_url,
    stream_generate_html,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
for name in (
    "httpx",
    "httpcore",
    "langchain",
    "langchain_core",
    "langchain_openai",
    "openai",
    "urllib3",
):
    logging.getLogger(name).setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

api_router = APIRouter(prefix="/frontend-api")


class UserDetailsResponse(BaseModel):
    profileId: int
    email: str
    username: str
    registeredAt: str
    isActive: bool = True
    updatedAt: str


class CreateSiteRequest(BaseModel):
    title: str | None = None
    prompt: str


class SiteGenerationRequest(BaseModel):
    prompt: str


class SiteResponse(BaseModel):
    id: int
    title: str
    htmlCodeUrl: str
    htmlCodeDownloadUrl: str
    screenshotUrl: str
    prompt: str
    createdAt: str
    updatedAt: str


class GeneratedSitesResponse(BaseModel):
    sites: list[SiteResponse]


@api_router.get("/hello")
async def hello():
    return {"message": "Привет из бекенда!"}


@api_router.get("/users/me", response_model=UserDetailsResponse)
async def users_me():
    return UserDetailsResponse(
        profileId=1,
        email="runcken@gmail.com",
        username="runcken",
        registeredAt="2025-06-15T18:29:56+00:00",
        updatedAt="2026-06-15T18:29:56+00:00",
        isActive=True,
    )


@api_router.post("/sites/create", response_model=SiteResponse, status_code=201)
async def create_site(payload: CreateSiteRequest):
    now = datetime.now(timezone.utc).isoformat()
    title = payload.title or payload.prompt[:30]
    return SiteResponse(
        id=1,
        title=title,
        prompt=payload.prompt,
        createdAt=now,
        updatedAt=now,
        htmlCodeUrl=public_url("index.html"),
        htmlCodeDownloadUrl=public_url("download/index.html"),
        screenshotUrl=public_url(f"screenshot.{settings.GOTENBERG.FORMAT.lower()}"),
    )


@api_router.post("/sites/{site_id}/generate")
async def generate_site(site_id: int, payload: SiteGenerationRequest | None = None):
    prompt = (payload.prompt if payload else "") or "Сайт про DeepSeek"
    return StreamingResponse(
        stream_generate_html(prompt),
        media_type="text/html; charset=utf-8",
        headers={"X-Site-Id": str(site_id)},
    )


@api_router.get("/sites/my", response_model=GeneratedSitesResponse)
async def my_sites():
    now = datetime.now(timezone.utc).isoformat()
    return GeneratedSitesResponse(
        sites=[
            SiteResponse(
                id=1,
                title="Мой сайт",
                prompt="",
                createdAt=now,
                updatedAt=now,
                htmlCodeUrl=public_url("index.html"),
                htmlCodeDownloadUrl=public_url("download/index.html"),
                screenshotUrl=public_url(f"screenshot.{settings.GOTENBERG.FORMAT.lower()}"),
            ),
        ],
    )


@api_router.get("/sites/{site_id}/html")
async def get_site_html(site_id: int, download: bool = False):
    logger.info("get_site_html: id=%s download=%s", site_id, download)
    try:
        data = await get_html_from_minio("index.html")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="site not generated")

    disposition = "attachment" if download else "inline"
    filename = f"site-{site_id}.html" if download else "index.html"

    return Response(
        content=data,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": f'{disposition}; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@api_router.get("/sites/{site_id}", response_model=SiteResponse)
async def get_site(site_id: int):
    now = datetime.now(timezone.utc).isoformat()
    return SiteResponse(
        id=site_id,
        title=f"Сайт {site_id}",
        prompt="",
        createdAt=now,
        updatedAt=now,
        htmlCodeUrl=public_url("index.html"),
        htmlCodeDownloadUrl=public_url("download/index.html"),
        screenshotUrl=public_url(f"screenshot.{settings.GOTENBERG.FORMAT.lower()}"),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Settings loaded:\n%s", settings.model_dump_json(indent=2))
    await ensure_bucket()
    yield


app = FastAPI(title="FastAI", version="0.1.1", lifespan=lifespan)
app.include_router(api_router)

app.mount(
    "/assets",
    StaticFiles(directory=FRONTEND_DIR / "assets"),
    name="assets",
)


@app.get("/")
async def index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/frontend-settings.json")
async def get_settings():
    return FileResponse(BASE_DIR / "frontend-settings.json")

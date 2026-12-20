import asyncio
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
EXAMPLE_FILE = Path(__file__).resolve().parent.parent / "sites/example.html"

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


@api_router.post("/sites/create", response_model=SiteResponse)
async def create_site(payload: CreateSiteRequest):
    now = datetime.now(timezone.utc).isoformat()
    return SiteResponse(
        id=1,
        title=payload.title or payload.prompt[:30],
        prompt=payload.prompt,
        createdAt=now,
        updatedAt=now,
        htmlCodeUrl="http://127.0.0.1:8000/frontend-api/sites/1/html",
        htmlCodeDownloadUrl="http://127.0.0.1:8000/frontend-api/sites/1/html?download=1",
        screenshotUrl="http://127.0.0.1:8000/assets/code-CfgZ_KzN.jpg",
    )


async def file_streamer(path: Path, chunk_size: int = 1024):
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            yield chunk
            await asyncio.sleep(0.2)


@api_router.post("/sites/{site_id}/generate")
async def generate_site(site_id: int, payload: SiteGenerationRequest | None = None):
    if not EXAMPLE_FILE.exists():
        raise HTTPException(status_code=500, detail="example.html not found")
    return StreamingResponse(
        file_streamer(EXAMPLE_FILE),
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
                title="Фан клуб Домино",
                prompt="Сайт любителей играть в домино",
                createdAt=now,
                updatedAt=now,
                htmlCodeUrl="http://127.0.0.1:8000/frontend-api/sites/1/html",
                htmlCodeDownloadUrl="http://127.0.0.1:8000/frontend-api/sites/1/html?download=1",
                screenshotUrl="http://127.0.0.1:8000/assets/code-CfgZ_KzN.jpg",
            ),
            SiteResponse(
                id=2,
                title="Кофейня «Утро»",
                prompt="Лендинг для кофейни",
                createdAt=now,
                updatedAt=now,
                htmlCodeUrl="http://127.0.0.1:8000/frontend-api/sites/2/html",
                htmlCodeDownloadUrl="http://127.0.0.1:8000/frontend-api/sites/2/html?download=1",
                screenshotUrl="http://127.0.0.1:8000/assets/code-CfgZ_KzN.jpg",
            ),
        ],
    )


@api_router.get("/sites/{site_id}/html")
async def get_site_html(site_id: int, download: bool = False):
    if not EXAMPLE_FILE.exists():
        raise HTTPException(status_code=404, detail="example.html not found")
    if download:
        return FileResponse(
            EXAMPLE_FILE,
            media_type="text/html; charset=utf-8",
            filename=f"site-{site_id}.html",
        )
    return FileResponse(
        EXAMPLE_FILE,
        media_type="text/html; charset=utf-8")


@api_router.get("/sites/{site_id}", response_model=SiteResponse)
async def get_site(site_id: int):
    now = datetime.now(timezone.utc).isoformat()
    return SiteResponse(
        id=site_id,
        title=f"Сайт {site_id}",
        prompt="Заглушка",
        createdAt=now,
        updatedAt=now,
        htmlCodeUrl=f"http://127.0.0.1:8000/frontend-api/sites/{site_id}/html",
        htmlCodeDownloadUrl=f"http://127.0.0.1:8000/frontend-api/sites/{site_id}/html?download=1",
        screenshotUrl="http://127.0.0.1:8000/assets/code-CfgZ_KzN.jpg",
    )


app = FastAPI(title="FastAI", version="0.1.1")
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

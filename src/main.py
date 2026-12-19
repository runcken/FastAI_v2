import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

api_router = APIRouter(prefix="/frontend-api")


@api_router.get("/hello")
async def hello():
    return {"message": "Привет из бекенда!"}


user_data = {
    "email": "example@example.com",
    "isActive": True,
    "profileId": "1",
    "registeredAt": "2025-06-15T18:29:56+00:00",
    "updatedAt": "2025-06-15T18:29:56+00:00",
    "username": "runcken",
}


class UserPublicProfile(BaseModel):
    email: str
    profileId: str
    username: str
    isActive: bool = True
    registeredAt: str
    updatedAt: str


@api_router.get("/users/me")
async def users_me(request: Request):
    return UserPublicProfile(**user_data)


class SiteCreateRequest(BaseModel):
    title: str
    prompt: str


class SiteCreateResponse(BaseModel):
    createdAt: str
    htmlCodeDownloadUrl: str
    htmlCodeUrl: str
    id: str
    prompt: str
    screenshotUrl: str
    title: str
    updatedAt: str


@api_router.post("/sites/create", response_model=SiteCreateResponse)
async def create_site(payload: SiteCreateRequest):
    return SiteCreateResponse(
       createdAt="2026-12-12T12:12:12+00:00",
       htmlCodeDownloadUrl="http://example.com/media/index.html?response-content-disposition=attachment",
       htmlCodeUrl="http://example.com/media/index.html",
       id="001",
       prompt="Сайт любителей играть в домино",
       screenshotUrl="http://example.com/media/index.png",
       title="Фан клуб Домино",
       updatedAt="2026-12-12T14:12:12+00:00",
    )


EXAMPLE_FILE = Path(__file__).resolve().parent.parent / "sites/example.html"


async def file_streamer(path: Path, chunk_size: int = 1024):
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            yield chunk
            await asyncio.sleep(0.5)


@api_router.post("/sites/{site_id}/generate")
async def generate_site(site_id: str):
    if not EXAMPLE_FILE.exists():
        raise HTTPException(status_code=500, detail="example.html not found")
    return StreamingResponse(
        file_streamer(EXAMPLE_FILE),
        media_type="text/html; charset=utf-8",
        headers={"X-Site-Id": site_id},
    )


@api_router.get("/sites/my", response_model=list[SiteCreateResponse])
async def get_my_sites():
    now = datetime.now(timezone.utc)

    def iso(dt: datetime) -> str:
        return dt.isoformat()

    return [
        SiteCreateResponse(
            id="001",
            title="Фан клуб Домино",
            prompt="Сайт любителей играть в домино",
            htmlCodeUrl="http://127.0.0.1:8000/frontend-api/sites/001",
            htmlCodeDownloadUrl="http://127.0.0.1:8000/frontend-api/sites/001?download=1",
            screenshotUrl="http://example.com/media/001.png",
            createdAt=iso(now - timedelta(days=5)),
            updatedAt=iso(now - timedelta(hours=3)),
        ),
        SiteCreateResponse(
            id="002",
            title="Кофейня «Утро»",
            prompt="Лендинг для кофейни с меню и картой",
            htmlCodeUrl="http://127.0.0.1:8000/frontend-api/sites/002",
            htmlCodeDownloadUrl="http://127.0.0.1:8000/frontend-api/sites/002?download=1",
            screenshotUrl="http://example.com/media/002.png",
            createdAt=iso(now - timedelta(days=14)),
            updatedAt=iso(now - timedelta(days=2)),
        ),
        SiteCreateResponse(
            id="003",
            title="Портфолио фотографа",
            prompt="Минималистичное портфолио с галереей",
            htmlCodeUrl="http://127.0.0.1:8000/frontend-api/sites/003",
            htmlCodeDownloadUrl="http://127.0.0.1:8000/frontend-api/sites/003?download=1",
            screenshotUrl="http://example.com/media/003.png",
            createdAt=iso(now - timedelta(hours=12)),
            updatedAt=iso(now - timedelta(hours=12)),
        ),
    ]


@api_router.get("/sites/{site_id}")
async def get_site(site_id: str):
    if not EXAMPLE_FILE.exists():
        raise HTTPException(status_code=404, detail="example.html not found")

    return StreamingResponse(
        file_streamer(EXAMPLE_FILE),
        media_type="text/html; charset=utf-8",
        headers={"X-Site-Id": site_id},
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

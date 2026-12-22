import asyncio
import logging
import re
from pathlib import Path

from html_page_generator import (
    AsyncDeepseekClient,
    AsyncPageGenerator,
    AsyncUnsplashClient,
)

from env_settings import settings

logger = logging.getLogger(__name__)

SITES_DIR = Path(__file__).resolve().parent.parent / "sites"
SITES_DIR.mkdir(parents=True, exist_ok=True)


def safe_filename(title: str) -> str:
    name = re.sub(r"[^\w\-]+", "_", title, flags=re.UNICODE).strip("_")
    return (name or "generated_page")[:80] + ".html"


def _as_text(chunk) -> str:
    if isinstance(chunk, str):
        return chunk
    if isinstance(chunk, (list, tuple)):
        return "".join(map(str, chunk))
    return str(chunk)


async def generate_html(
    prompt: str,
    *,
    site_id: int | None = None,
    on_chunk=None,
) -> tuple[str, Path]:
    unsplash_key = settings.UNSPLASH.API_KEY.get_secret_value()
    deepseek_key = settings.DEEPSEEK.API_KEY.get_secret_value()
    unsplash_timeout = settings.UNSPLASH.TIMEOUT or 10

    async with (
        AsyncUnsplashClient.setup(unsplash_key, timeout=unsplash_timeout),
        AsyncDeepseekClient.setup(deepseek_key),
    ):
        generator = AsyncPageGenerator(debug_mode=settings.DEBUG)

        async for chunk in generator(prompt):
            logger.debug("chunk type=%s repl=%r", type(chunk).__name__, chunk)
            text = _as_text(chunk)
            if on_chunk is not None:
                await on_chunk(text)

        page = generator.html_page

    filename = f"{site_id}.html" if site_id is not None else safe_filename(page.title)
    out_path = SITES_DIR / filename
    out_path.write_text(page.html_code, encoding="utf-8")

    return page.title, out_path


async def stream_generate_html(prompt: str, site_id: int):
    queue: asyncio.Queue[str | None] = asyncio.Queue()

    async def on_chunk(chunk: str):
        await queue.put(chunk)

    async def runner():
        try:
            title, path = await generate_html(prompt, site_id=site_id, on_chunk=on_chunk)
            await queue.put(f"\n<!-- SAVED: {path.name} | TITLE: {title} -->")
        except Exception as e:  # noqa: BLE001
            logger.exception("Генерация site_id=%s упала", site_id)
            await queue.put(f"\n<!-- ERROR: {e} -->")
        finally:
            await queue.put(None)

    task = asyncio.create_task(runner())

    try:
        while True:
            chunk = await queue.get()
            if chunk is None:
                break
            yield chunk
    finally:
        await task

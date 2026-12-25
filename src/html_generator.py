import asyncio
import logging
import re
import uuid
from pathlib import Path

import aioboto3
import httpx
from botocore.config import Config
from botocore.exceptions import ClientError
from furl import furl
from html_page_generator import (
    AsyncDeepseekClient,
    AsyncPageGenerator,
    AsyncUnsplashClient,
)

from env_settings import settings

logger = logging.getLogger(__name__)

SITES_DIR = Path(__file__).resolve().parent.parent / "sites"
SITES_DIR.mkdir(parents=True, exist_ok=True)
INDEX_FILE = SITES_DIR / "index.html"


_session = aioboto3.Session()
_s3_config = Config(
    signature_version="s3v4",
    s3={"addressing_style": "path"},
    connect_timeout=settings.MINIO.CONNECT_TIMEOUT,
    read_timeout=settings.MINIO.READ_TIMEOUT,
    max_pool_connections=settings.MINIO.MAX_POOL_CONNECTIONS,
)


def _s3_client_cm():
    scheme = "https" if settings.MINIO.SECURE else "http"
    return _session.client(
        "s3",
        endpoint_url=f"{scheme}://{settings.MINIO.ENDPOINT}",
        aws_access_key_id=settings.MINIO.ACCESS_KEY.get_secret_value(),
        aws_secret_access_key=settings.MINIO.SECRET_KEY.get_secret_value(),
        region_name=settings.MINIO.REGION,
        config=_s3_config,
    )


def public_url(object_name: str) -> str:
    scheme = "https" if settings.MINIO.SECURE else "http"
    return f"{scheme}://{settings.MINIO.ENDPOINT}/{settings.MINIO.BUCKET}/{object_name}"


async def ensure_bucket() -> None:
    bucket = settings.MINIO.BUCKET
    async with _s3_client_cm() as s3:
        try:
            await s3.head_bucket(Bucket=bucket)
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchBucket"}:
                await s3.create_bucket(Bucket=bucket)
                logger.info("Создан MinIO-бакет: %s", bucket)
            else:
                raise


async def upload_html_to_minio(
    html_code: str,
    object_name: str = "index.html",
    *,
    disposition: str = "inline",
) -> str:
    await ensure_bucket()
    data = html_code.encode("utf-8")
    async with _s3_client_cm() as s3:
        await s3.put_object(
            Bucket=settings.MINIO.BUCKET,
            Key=object_name,
            Body=data,
            ContentType="text/html; charset=utf-8",
            ContentDisposition=f'{disposition}; filename="index.html"',
            CacheControl="no-store, no-cache, must-revalidate",
        )
    return object_name


def _guess_image_content_type(url: str) -> str:
    ext = furl(url).path.segments[-1].rsplit(".", 1)[-1].lower()
    return {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "gif": "image/gif",
    }.get(ext, "image/png")


async def upload_image_to_minio(image_url: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(image_url)
        resp.raise_for_status()
        data = resp.content
        ct = resp.headers.get("content-type", "").split(";")[0].strip()
        content_type = ct or _guess_image_content_type(image_url)

    filename = furl(image_url).path.segments[-1] or "image.png"
    object_name = f"images/{filename}"

    await ensure_bucket()
    async with _s3_client_cm() as s3:
        await s3.put_object(
            Bucket=settings.MINIO.BUCKET,
            Key=object_name,
            Body=data,
            ContentType=content_type,
            ContentDisposition=f'inline; filename="{filename}"',
            CacheControl="no-cache, no-store, must-revalidate",
        )
    return object_name


async def generate_screenshot(html_code: str) -> bytes | None:
    limits = httpx.Limits(max_connections=settings.GOTENBERG.MAX_CONNECTIONS)
    try:
        async with httpx.AsyncClient(
            base_url=settings.GOTENBERG.URL,
            timeout=settings.GOTENBERG.TIMEOUT,
            limits=limits,
        ) as client:
            response = await client.post(
                "/forms/chromium/screenshot/html",
                files={
                    "index.html": (
                        "index.html",
                        html_code.encode("utf-8"),
                        "text/html",
                    ),
                },
                data={
                    "width": str(settings.GOTENBERG.WIDTH),
                    "format": settings.GOTENBERG.FORMAT,
                    "waitDelay": f"{settings.GOTENBERG.WAIT_DELAY}s",
                },
            )
            response.raise_for_status()
            return response.content
    except httpx.HTTPStatusError as e:
        logger.error(
            "Gotenberg вернул ошибку %s: %s",
            e.response.status_code,
            e.response.text,
        )
        return None
    except httpx.HTTPError as e:
        logger.exception("Gotenberg недоступен: %s", e)
        return None


async def upload_screenshot_to_minio(screenshot_bytes: bytes) -> str:
    fmt = settings.GOTENBERG.FORMAT.lower()
    content_type = {
        "png": "image/png",
        "jpeg": "image/jpeg",
        "jpg": "image/jpeg",
        "webp": "image/webp",
    }.get(fmt, "image/png")
    object_name = f"screenshot.{fmt}"

    await ensure_bucket()
    async with _s3_client_cm() as s3:
        await s3.put_object(
            Bucket=settings.MINIO.BUCKET,
            Key=object_name,
            Body=screenshot_bytes,
            ContentType=content_type,
            ContentDisposition=f'inline; filename="{object_name}"',
            CacheControl="no-store, no-cache, must-revalidate",
        )
    return object_name


async def get_html_from_minio(object_name: str = "index.html") -> bytes:
    async with _s3_client_cm() as s3:
        try:
            obj = await s3.get_object(
                Bucket=settings.MINIO.BUCKET,
                Key=object_name,
            )
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchKey", "NoSuchBucket"}:
                raise FileNotFoundError(object_name) from e
            raise
        return await obj["Body"].read()


async def get_image_from_minio(object_name: str) -> tuple[bytes, str]:
    async with _s3_client_cm() as s3:
        try:
            obj = await s3.get_object(
                Bucket=settings.MINIO.BUCKET,
                Key=object_name,
            )
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchKey", "NoSuchBucket"}:
                raise FileNotFoundError(object_name) from e
            raise
        data = await obj["Body"].read()
        content_type = obj.get("ContentType", "application/octet-stream")
        return data, content_type


_IMG_SRC_RE = re.compile(r'<img[^>]+src="(https://images\.unsplash\.com/[^"]+)"')


async def replace_images_with_minio(html_code: str) -> str:
    urls = set(_IMG_SRC_RE.findall(html_code))
    mapping: dict[str, str] = {}
    for url in urls:
        try:
            obj = await upload_image_to_minio(url)
            mapping[url] = public_url(obj)
        except Exception:
            logger.exception("Не удалось загрузить изображение %s", url)

    for orig, new in mapping.items():
        html_code = html_code.replace(orig, new)
    return html_code


def _as_text(chunk) -> str:
    if isinstance(chunk, str):
        return chunk
    if isinstance(chunk, (list, tuple)):
        return "".join(map(str, chunk))
    return str(chunk)


async def generate_html(prompt: str, *, on_chunk=None) -> tuple[str, str]:
    unsplash_key = settings.UNSPLASH.API_KEY.get_secret_value()
    deepseek_key = settings.DEEPSEEK.API_KEY.get_secret_value()
    unsplash_timeout = settings.UNSPLASH.TIMEOUT or 10

    async with (
        AsyncUnsplashClient.setup(unsplash_key, timeout=unsplash_timeout),
        AsyncDeepseekClient.setup(deepseek_key),
    ):
        generator = AsyncPageGenerator(debug_mode=False)

        async for chunk in generator(prompt):
            text = _as_text(chunk)
            if on_chunk is not None:
                await on_chunk(text)

        page = generator.html_page

    html_code = await replace_images_with_minio(page.html_code)

    INDEX_FILE.write_text(html_code, encoding="utf-8")

    await upload_html_to_minio(html_code, "index.html", disposition="inline")
    await upload_html_to_minio(html_code, "download/index.html", disposition="attachment")

    screenshot_bytes = await generate_screenshot(html_code)
    if screenshot_bytes:
        await upload_screenshot_to_minio(screenshot_bytes)
    else:
        logger.warning("Скриншот не сгенерирован, screenshotUrl может быть битым")

    return page.title, "index.html"


_active_generation: dict[str, asyncio.Task] = {}


async def _run_generation(
    job_id: str,
    prompt: str,
    queue: asyncio.Queue[str | None],
    on_chunk,
) -> None:
    try:
        title, object_name = await generate_html(prompt, on_chunk=on_chunk)
        await queue.put(f"\n<!-- SAVED: {object_name} | TITLE: {title} -->")
    except asyncio.CancelledError:
        logger.info("Генерация job_id=%s отменена", job_id)
        raise
    except Exception as e:
        logger.exception("Генерация job_id=%s упала", job_id)
        await queue.put(f"\n<!-- ERROR: {e} -->")
    finally:
        await queue.put(None)
        _active_generation.pop(job_id, None)
        logger.info("Генерация job_id=%s завершена", job_id)


async def _drain_queue(queue: asyncio.Queue[str | None]):
    while True:
        chunk = await queue.get()
        if chunk is None:
            break
        yield chunk


async def stream_generate_html(prompt: str):
    job_id = uuid.uuid4().hex
    queue: asyncio.Queue[str | None] = asyncio.Queue()

    async def on_chunk(chunk: str):
        await queue.put(chunk)

    task = asyncio.create_task(
        _run_generation(job_id, prompt, queue, on_chunk),
        name=f"generate-{job_id}",
    )
    _active_generation[job_id] = task
    logger.info("Запущена генерация job_id=%s", job_id)

    try:
        async for chunk in _drain_queue(queue):
            yield chunk
    except asyncio.CancelledError:
        logger.info(
            "Клиент отключился от стрима job_id=%s. Генерация продолжается в фоне.",
            job_id,
        )
        raise
    finally:
        if task.done():
            logger.info("Стрим job_id=%s завершён", job_id)
        else:
            logger.info(
                "Стрим job_id=%s закрыт, задача всё ещё работает в фоне",
                job_id,
            )

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings


@retry(
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.TransportError)),
    stop=stop_after_attempt(settings.http_max_retries),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
def fetch_records() -> list[dict]:
    with httpx.Client(
        timeout=settings.http_timeout_seconds,
        follow_redirects=True,
    ) as client:
        response = client.get(settings.api_url)
        response.raise_for_status()

        data = response.json()

    if not isinstance(data, list):
        raise TypeError("API response must be a JSON array")

    if not all(isinstance(item, dict) for item in data):
        raise TypeError("Every API array item must be a JSON object")

    return data

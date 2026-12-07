"""API client for Zenarmor on OPNsense."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp


class ZenarmorApiError(Exception):
    """Base exception for Zenarmor API errors."""


class ZenarmorAuthError(ZenarmorApiError):
    """Authentication error (401/403)."""


class ZenarmorConnectionError(ZenarmorApiError):
    """Connection or timeout error."""


class ZenarmorApiClient:
    """Client to query Zenarmor status via the OPNsense REST API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        api_key: str,
        api_secret: str,
        verify_ssl: bool = False,
    ) -> None:
        """Initialize the API client."""
        self._session = session
        clean_host = host.strip().removeprefix("https://").removeprefix("http://").rstrip("/")
        self._base_url = f"https://{clean_host}:{port}"
        self._auth = aiohttp.BasicAuth(api_key.strip(), api_secret.strip())
        self._verify_ssl = verify_ssl

    async def async_get_status(self) -> dict[str, Any]:
        """Fetch /api/zenarmor/status from OPNsense."""
        url = f"{self._base_url}/api/zenarmor/status"
        try:
            async with asyncio.timeout(15):
                async with self._session.get(
                    url,
                    auth=self._auth,
                    ssl=self._verify_ssl,
                ) as resp:
                    if resp.status in (401, 403):
                        raise ZenarmorAuthError(
                            f"Authentication failed (HTTP {resp.status})"
                        )
                    if resp.status != 200:
                        text = await resp.text()
                        raise ZenarmorApiError(
                            f"Unexpected HTTP {resp.status}: {text[:200]}"
                        )
                    data = await resp.json(content_type=None)
                    if not isinstance(data, dict):
                        raise ZenarmorApiError("Invalid JSON response from Zenarmor API")
                    return data
        except (ZenarmorAuthError, ZenarmorApiError):
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise ZenarmorConnectionError(f"Cannot reach {url}: {err}") from err

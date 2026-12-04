"""Local UniFi OS Network API client."""
from __future__ import annotations

import asyncio
import ssl
import aiohttp


class UniFiError(Exception):
    """Controller request failed."""


class AuthenticationError(UniFiError):
    """Invalid credentials."""


class UniFiAPI:
    def __init__(self, host, port, username, password, site, verify_ssl):
        self.base = f"https://{host}:{port}"
        self.username = username
        self.password = password
        self.site = site
        self.ssl = ssl.create_default_context() if verify_ssl else False
        self.session = None
        self.csrf = None
        self.lock = asyncio.Lock()

    async def close(self):
        if self.session is not None:
            await self.session.close()
            self.session = None
        self.csrf = None

    async def login(self):
        await self.close()
        self.session = aiohttp.ClientSession(
            cookie_jar=aiohttp.CookieJar(unsafe=True),
            timeout=aiohttp.ClientTimeout(total=15),
        )
        try:
            async with self.session.post(
                self.base + "/api/auth/login",
                json={"username": self.username, "password": self.password},
                ssl=self.ssl,
                allow_redirects=False,
            ) as response:
                if response.status in (400, 401, 403):
                    raise AuthenticationError("Login rejected")
                if response.status != 200:
                    raise UniFiError(f"Login HTTP {response.status}")
                self.csrf = response.headers.get("X-CSRF-Token")
        except Exception:
            await self.close()
            raise

    async def request(self, method, path, body=None, *, v2=False):
        async with self.lock:
            for attempt in range(2):
                if self.session is None:
                    await self.login()
                headers = {"X-CSRF-Token": self.csrf} if self.csrf else {}
                async with self.session.request(
                    method, self.base + ("/proxy/network/v2/api/site/" if v2 else "/proxy/network/api/s/") + self.site + path,
                    json=body, headers=headers, ssl=self.ssl,
                    allow_redirects=False,
                ) as response:
                    if response.status == 401 and attempt == 0:
                        await response.read()
                        await self.login()
                        continue
                    if not 200 <= response.status < 300:
                        raise UniFiError(f"{method} {path}: HTTP {response.status}")
                    self.csrf = response.headers.get("X-CSRF-Token", self.csrf)
                    if v2:
                        if not await response.read():
                            return None
                        return await response.json()
                    data = await response.json()
                    if data.get("meta", {}).get("rc") != "ok":
                        raise UniFiError("Network API rejected request")
                    return data.get("data", [])
            raise AuthenticationError("Session expired")

    async def networks(self):
        return [
            n for n in await self.request("GET", "/rest/networkconf")
            if n.get("purpose") == "wan" and n.get("enabled", True)
        ]

    async def devices(self):
        return await self.request("GET", "/stat/device")

    async def wan_configuration(self):
        return await self.request("GET", "/wan/load-balancing/configuration", v2=True)

    async def update_wan_configuration(self, config):
        return await self.request("PUT", "/wan/load-balancing/configuration", config, v2=True)

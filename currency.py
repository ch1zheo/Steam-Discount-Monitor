import asyncio
import time
from typing import Dict, Optional

import aiohttp

_CACHE = {"rates": {}, "ts": 0.0}
_cache_lock = asyncio.Lock()
CACHE_TTL = 6 * 60 * 60

RATES_URL = "https://open.er-api.com/v6/latest/USD"


async def get_rates_to_usd(session: aiohttp.ClientSession) -> Dict[str, float]:
    now = time.time()
    if _CACHE["rates"] and now - _CACHE["ts"] < CACHE_TTL:
        return _CACHE["rates"]

    async with _cache_lock:
        now = time.time()
        if _CACHE["rates"] and now - _CACHE["ts"] < CACHE_TTL:
            return _CACHE["rates"]

        async with session.get(RATES_URL, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            resp.raise_for_status()
            data = await resp.json(content_type=None)

        rates = data.get("rates") if isinstance(data, dict) else None
        if isinstance(rates, dict) and rates:
            _CACHE["rates"] = rates
            _CACHE["ts"] = now
            return rates
        return {}


async def to_usd(session: aiohttp.ClientSession, amount: Optional[float],
                 currency: str) -> Optional[float]:
    if amount is None:
        return None
    try:
        rates = await get_rates_to_usd(session)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
        print(f"[currency] Failed to retrieve exchange rates: {e}")
        return None
    rate = rates.get(currency)
    if not rate:
        return None
    return amount / rate

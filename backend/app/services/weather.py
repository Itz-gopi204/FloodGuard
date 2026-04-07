from typing import Dict

import httpx


async def get_current_weather(lat: float, lon: float) -> Dict:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,precipitation,wind_speed_10m"
        "&hourly=precipitation_probability"
    )
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()

    return {
        "lat": lat,
        "lon": lon,
        "elevation_m": payload.get("elevation", 0.0),
        "is_below_sea_level": bool((payload.get("elevation", 0.0) or 0.0) < 0),
        "current": payload.get("current", {}),
        "hourly": payload.get("hourly", {}),
        "source": "open-meteo",
    }

from typing import Any, Dict

from app.services.satellite import analyze_satellite_flood_signal
from app.services.trend import get_bilstm_trend_signal
from app.services.weather import get_current_weather


async def predict_flood_probability(lat: float, lon: float) -> Dict[str, Any]:
    weather = await get_current_weather(lat, lon)
    satellite = await analyze_satellite_flood_signal(lat, lon)
    trend = await get_bilstm_trend_signal(lat, lon)

    current = weather.get("current", {})
    hourly = weather.get("hourly", {})

    precipitation = float(current.get("precipitation", 0.0) or 0.0)
    wind_speed = float(current.get("wind_speed_10m", 0.0) or 0.0)
    elevation_m = float(weather.get("elevation_m", 0.0) or 0.0)
    rain_prob = 0.0
    hourly_probs = hourly.get("precipitation_probability")
    if isinstance(hourly_probs, list) and hourly_probs:
        rain_prob = float(hourly_probs[0]) / 100.0

    water_ratio = float(satellite.get("water_ratio", 0.0) or 0.0)
    trend_risk = float(trend.get("trend_risk_score", 0.0) or 0.0)
    lowland_factor = max(0.0, 1.0 - min(max(elevation_m, 0.0) / 50.0, 1.0))
    below_sea_bonus = 0.2 if elevation_m < 0 else 0.0

    raw_score = (
        (0.30 * rain_prob)
        + (0.20 * min(precipitation / 20.0, 1.0))
        + (0.25 * water_ratio)
        + (0.10 * lowland_factor)
        + (0.15 * trend_risk)
        + below_sea_bonus
    )
    flood_probability = max(0.0, min(raw_score - min(wind_speed / 120.0, 0.05), 1.0))

    factors = {
        "rain_probability": round(rain_prob, 3),
        "precipitation_intensity": round(min(precipitation / 20.0, 1.0), 3),
        "satellite_water_ratio": round(water_ratio, 3),
        "ai_model_confidence": round(float(satellite.get("model_confidence", 0.0)), 3),
        "elevation_m": round(elevation_m, 2),
        "lowland_factor": round(lowland_factor, 3),
        "below_sea_level": 1.0 if elevation_m < 0 else 0.0,
        "trend_risk_score_30d_bilstm": round(trend_risk, 3),
        "wind_penalty": round(min(wind_speed / 120.0, 0.05), 3),
    }
    return {
        "flood_probability": round(flood_probability, 3),
        "contributing_factors": factors,
        "satellite_source": str(satellite.get("satellite_source", "unknown")),
        "segmented_overlay_base64": str(satellite.get("segmented_overlay_base64", "")),
        "trend": trend,
    }

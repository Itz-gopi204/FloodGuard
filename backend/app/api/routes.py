from fastapi import APIRouter

from app.models.schemas import (
    FloodPredictRequest,
    FloodPredictResponse,
    GeoPointRequest,
    RiskMapResponse,
)
from app.services.alerts import generate_alert_message
from app.services.flood_model import predict_flood_probability
from app.services.risk import build_risk_map
from app.services.weather import get_current_weather

router = APIRouter()


@router.get("/weather/current")
async def weather_current(lat: float, lon: float) -> dict:
    return await get_current_weather(lat, lon)


@router.post("/flood/predict", response_model=FloodPredictResponse)
async def flood_predict(payload: FloodPredictRequest) -> FloodPredictResponse:
    result = await predict_flood_probability(lat=payload.lat, lon=payload.lon)
    probability = float(result["flood_probability"])
    factors = result["contributing_factors"]
    risk_level = "LOW"
    if probability >= 0.7:
        risk_level = "HIGH"
    elif probability >= 0.4:
        risk_level = "MEDIUM"

    return FloodPredictResponse(
        flood_probability=probability,
        risk_level=risk_level,
        contributing_factors=factors,
        satellite_source=str(result.get("satellite_source", "unknown")),
        segmented_overlay_base64=str(result.get("segmented_overlay_base64", "")),
        trend=result.get("trend", {}),
    )


@router.post("/risk/map", response_model=RiskMapResponse)
async def risk_map(payload: GeoPointRequest) -> RiskMapResponse:
    geojson = await build_risk_map(payload.lat, payload.lon, payload.radius_km)
    return RiskMapResponse(type="FeatureCollection", features=geojson["features"])


@router.post("/alerts/simulate")
async def simulate_alert(payload: FloodPredictRequest) -> dict:
    result = await predict_flood_probability(lat=payload.lat, lon=payload.lon)
    probability = float(result["flood_probability"])
    factors = result["contributing_factors"]
    message = generate_alert_message(payload.lat, payload.lon, probability, factors)
    return {"alert": message, "probability": probability}

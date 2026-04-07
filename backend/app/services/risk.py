from typing import Dict, List

from app.services.flood_model import predict_flood_probability


async def build_risk_map(lat: float, lon: float, radius_km: float) -> Dict:
    offsets = [-0.02, 0.0, 0.02]
    features: List[Dict] = []

    for dlat in offsets:
        for dlon in offsets:
            result = await predict_flood_probability(lat + dlat, lon + dlon)
            p = float(result["flood_probability"])
            features.append(
                {
                    "type": "Feature",
                    "properties": {"risk": p, "radius_km": radius_km},
                    "geometry": {
                        "type": "Point",
                        "coordinates": [round(lon + dlon, 6), round(lat + dlat, 6)],
                    },
                }
            )

    return {"type": "FeatureCollection", "features": features}

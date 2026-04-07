from typing import Dict


def generate_alert_message(
    lat: float, lon: float, probability: float, factors: Dict[str, float]
) -> str:
    if probability >= 0.7:
        level = "SEVERE"
        action = "Move to higher ground and avoid low-lying roads."
    elif probability >= 0.4:
        level = "WATCH"
        action = "Prepare emergency kit and monitor updates."
    else:
        level = "NORMAL"
        action = "No immediate action needed."

    return (
        f"[{level}] Flood risk at ({lat:.4f}, {lon:.4f}) is {probability:.2f}. "
        f"Key factors: rain={factors.get('rain_probability', 0)}, "
        f"satellite={factors.get('satellite_signal', 0)}. {action}"
    )

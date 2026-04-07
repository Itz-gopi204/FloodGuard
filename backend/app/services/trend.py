import os
from datetime import date, timedelta
from typing import Dict, List

import httpx
import torch
import torch.nn as nn


class BiLSTMForecaster(nn.Module):
    def __init__(self, input_size: int = 3, hidden_size: int = 32, num_layers: int = 2):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden_size * 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        last = out[:, -1, :]
        return self.head(last)


_trend_model = None
_trend_model_loaded = False


def _load_trend_model() -> nn.Module | None:
    global _trend_model, _trend_model_loaded
    if _trend_model is None:
        ckpt = os.getenv("BILSTM_MODEL_PATH", "").strip()
        if not ckpt or not os.path.exists(ckpt):
            _trend_model_loaded = False
            return None
        model = BiLSTMForecaster()
        state = torch.load(ckpt, map_location="cpu")
        model.load_state_dict(state, strict=False)
        model.eval()
        _trend_model = model
        _trend_model_loaded = True
    return _trend_model


async def _fetch_past_30d_weather(lat: float, lon: float) -> Dict:
    end = date.today()
    start = end - timedelta(days=30)
    url = (
        "https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={lat}&longitude={lon}"
        f"&start_date={start.isoformat()}&end_date={end.isoformat()}"
        "&daily=precipitation_sum,temperature_2m_mean,wind_speed_10m_max"
        "&timezone=auto"
    )
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.get(url)
        res.raise_for_status()
        return res.json()


def _normalize_daily_series(weather_payload: Dict) -> List[List[float]]:
    daily = weather_payload.get("daily", {})
    rain = daily.get("precipitation_sum", []) or []
    temp = daily.get("temperature_2m_mean", []) or []
    wind = daily.get("wind_speed_10m_max", []) or []

    length = min(len(rain), len(temp), len(wind))
    if length == 0:
        return []

    rows = []
    for i in range(length):
        rows.append([float(rain[i] or 0.0), float(temp[i] or 0.0), float(wind[i] or 0.0)])

    cols = list(zip(*rows))
    mins = [min(c) for c in cols]
    maxs = [max(c) for c in cols]

    normalized = []
    for row in rows:
        normalized_row = []
        for idx, value in enumerate(row):
            d = maxs[idx] - mins[idx]
            normalized_row.append(0.0 if d == 0 else (value - mins[idx]) / d)
        normalized.append(normalized_row)
    return normalized


async def get_bilstm_trend_signal(lat: float, lon: float) -> Dict[str, float]:
    payload = await _fetch_past_30d_weather(lat, lon)
    seq = _normalize_daily_series(payload)
    if not seq:
        return {"trend_risk_score": 0.0, "history_days": 0}

    model = _load_trend_model()
    if model is None:
        return {"trend_risk_score": 0.0, "history_days": len(seq), "model_loaded": 0.0}

    tensor = torch.tensor([seq], dtype=torch.float32)
    with torch.no_grad():
        pred = model(tensor).item()
    return {
        "trend_risk_score": round(float(pred), 4),
        "history_days": len(seq),
        "model_loaded": 1.0 if _trend_model_loaded else 0.0,
    }

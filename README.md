# FloodGuard

AI-powered flood intelligence platform that combines **satellite image segmentation**, **live weather signals**, and **elevation/sea-level context** to estimate flood risk for a location.

Built for **Hack to Crack 2.0** and re-engineered as a complete, extensible project.

---

## Achievements

FloodGuard won **Best Implementation Award** at Hack to Crack 2.0.

Winning photos are stored in `Images/`:

```md
![Best UI/UX and Implementation Award](Images/BestUIUX&Implementation.jpeg)
![FloodGuard Dashboard](Images/DashBoard.jpeg)
![Stage Moment](Images/Stage.jpeg)
```

> Update these names only if you rename files again.

---

## What FloodGuard Does

- Ingests satellite imagery for a target latitude/longitude.
- Uses a pretrained segmentation model to estimate water-heavy pixel ratio.
- Pulls current weather + precipitation probability from API.
- Reads elevation and whether the region is below sea level.
- Combines all signals into a final flood probability score.
- Classifies risk (`LOW`, `MEDIUM`, `HIGH`) and supports alert generation.

---

## AI and Data Flow

1. User enters `lat/lon` in frontend dashboard.
2. Frontend calls backend prediction endpoints.
3. Backend downloads satellite tile for that region.
4. Backend runs pretrained AI segmentation model:
   - `facebook/mask2former-swin-large-ade-semantic`
5. Backend extracts water-like semantic classes (`water/river/sea/lake`) and computes `water_ratio`.
6. Backend calls weather API (Open-Meteo) for:
   - precipitation
   - precipitation probability
   - wind speed
   - elevation
7. Risk engine fuses:
   - weather intensity
   - rainfall probability
   - satellite water ratio
   - lowland factor from elevation
   - below-sea-level bonus
8. Flood probability and factors are returned to UI and alert API.

---

## Key Features

- **AI segmentation from satellite imagery** (existing pretrained model, no training)
- **Weather-aware flood scoring**
- **Elevation and sea-level sensitivity**
- **Flood risk map grid generation**
- **Alert simulation endpoint**
- **Simple dashboard for rapid analysis**

---

## Tech Stack

- **Frontend:** React + Vite + TypeScript
- **Backend:** FastAPI (Python)
- **AI/ML:** Hugging Face Transformers + PyTorch + Pillow + NumPy
- **Data/API:** Open-Meteo API + Sentinel-2 (Sentinel Hub Process API, ArcGIS fallback)
- **Database:** MongoDB (ready for persistence/history expansion)
- **Containerization:** Docker + Docker Compose

---

## Project Structure

```text
FloodGuard/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py              # API routes (weather, predict, map, alerts)
│   │   ├── core/
│   │   ├── models/
│   │   │   └── schemas.py             # Request/response contracts
│   │   ├── services/
│   │   │   ├── satellite.py           # Satellite tile fetch + AI segmentation
│   │   │   ├── weather.py             # Weather + elevation ingestion
│   │   │   ├── flood_model.py         # Multi-signal risk scoring engine
│   │   │   ├── risk.py                # Geo risk grid generation
│   │   │   └── alerts.py              # Human-readable alert builder
│   │   └── main.py                    # FastAPI app entrypoint
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── services/
│   │   │   └── api.ts                 # Backend API client
│   │   ├── App.tsx                    # Dashboard UI
│   │   └── main.tsx                   # React bootstrap
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## API Reference

### Health
- `GET /health`

### Weather
- `GET /api/v1/weather/current?lat=<LAT>&lon=<LON>`
- Returns weather fields + elevation metadata.

### Flood Prediction
- `POST /api/v1/flood/predict`
```json
{
  "lat": 23.8103,
  "lon": 90.4125
}
```

Returns:
- `flood_probability`
- `risk_level`
- `contributing_factors` (`rain_probability`, `precipitation_intensity`, `satellite_water_ratio`, `elevation_m`, etc.)

### Risk Map
- `POST /api/v1/risk/map`
```json
{
  "lat": 23.8103,
  "lon": 90.4125,
  "radius_km": 5
}
```

### Alert Simulation
- `POST /api/v1/alerts/simulate`
```json
{
  "lat": 23.8103,
  "lon": 90.4125
}
```

---

## Local Setup

### Prerequisites
- Docker Desktop installed and running
- Internet connection (for weather API + first-time model download)
- Optional Sentinel Hub credentials for direct Sentinel-2:
  - `SENTINELHUB_CLIENT_ID`
  - `SENTINELHUB_CLIENT_SECRET`
- Optional pretrained BiLSTM checkpoint path:
  - `BILSTM_MODEL_PATH`

### Run (Recommended)

```bash
docker compose up --build
```

Open:
- Frontend: http://localhost:5173
- FastAPI docs: http://localhost:8000/docs

---

## Notes on First Run

- The segmentation model is downloaded on first use; first prediction may be slower.
- Subsequent predictions are faster due to local cache reuse.

---

## Why This Is AI-Powered

FloodGuard does not use random heuristics for satellite understanding. It uses a real pretrained semantic segmentation model to interpret scene composition and extract water-dominant regions, then fuses those outputs with dynamic weather and elevation intelligence for risk estimation.

---

## Roadmap

- Persist prediction history to MongoDB for trend analysis.
- Add map visualization (heatmap + layer toggle).
- Add scheduled monitoring for vulnerable locations.
- Add SMS/Email/Push notification channels.
- Add explainability panel for each risk factor over time.

---

## Team and Credits

- Project: FloodGuard
- Event: Hack to Crack 2.0
- Award: Best Implementation

Add contributor names, LinkedIn/GitHub links, and photos in this section.

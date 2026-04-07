import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1"
});

export type PredictionResponse = {
  flood_probability: number;
  risk_level: string;
  contributing_factors: Record<string, number>;
  satellite_source: string;
  segmented_overlay_base64: string;
  trend: Record<string, number>;
};

export async function getWeather(lat: number, lon: number) {
  const { data } = await api.get("/weather/current", { params: { lat, lon } });
  return data;
}

export async function getPrediction(lat: number, lon: number) {
  const { data } = await api.post<PredictionResponse>("/flood/predict", { lat, lon });
  return data;
}

export async function getRiskMap(lat: number, lon: number, radius_km = 5) {
  const { data } = await api.post("/risk/map", { lat, lon, radius_km });
  return data;
}

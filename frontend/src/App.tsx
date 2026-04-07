import { useState } from "react";
import L from "leaflet";
import { MapContainer, Marker, TileLayer, useMapEvents } from "react-leaflet";
import { getPrediction, getRiskMap, getWeather, type PredictionResponse } from "./services/api";
import marker2x from "leaflet/dist/images/marker-icon-2x.png";
import marker from "leaflet/dist/images/marker-icon.png";
import shadow from "leaflet/dist/images/marker-shadow.png";

L.Icon.Default.mergeOptions({
  iconRetinaUrl: marker2x,
  iconUrl: marker,
  shadowUrl: shadow
});

type LatLon = { lat: number; lon: number };

function LocationPicker({ onSelect }: { onSelect: (value: LatLon) => void }) {
  useMapEvents({
    click: (event) => {
      onSelect({ lat: event.latlng.lat, lon: event.latlng.lng });
    }
  });
  return null;
}

export default function App() {
  const [lat, setLat] = useState(23.8103);
  const [lon, setLon] = useState(90.4125);
  const [weather, setWeather] = useState<Record<string, any> | null>(null);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [riskFeatures, setRiskFeatures] = useState<number>(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>("");

  async function runAnalysis() {
    setLoading(true);
    setError("");
    try {
      const [w, p, m] = await Promise.all([
        getWeather(lat, lon),
        getPrediction(lat, lon),
        getRiskMap(lat, lon, 5)
      ]);
      setWeather(w);
      setPrediction(p);
      setRiskFeatures(m.features?.length ?? 0);
    } catch {
      setError("Analysis failed. Check API connection and model setup.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main style={{ maxWidth: 1120, margin: "0 auto", fontFamily: "Inter, Arial, sans-serif", padding: 20 }}>
      <h1>FloodGuard AI</h1>
      <p>Select a location on map and run AI flood intelligence.</p>

      <section
        style={{
          display: "grid",
          gridTemplateColumns: "1.3fr 1fr",
          gap: 16,
          alignItems: "start"
        }}
      >
        <div style={{ border: "1px solid #ddd", borderRadius: 12, overflow: "hidden" }}>
          <MapContainer center={[lat, lon]} zoom={10} style={{ height: 420, width: "100%" }}>
            <TileLayer
              attribution='&copy; OpenStreetMap contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <Marker position={[lat, lon]} />
            <LocationPicker
              onSelect={(value) => {
                setLat(Number(value.lat.toFixed(6)));
                setLon(Number(value.lon.toFixed(6)));
              }}
            />
          </MapContainer>
        </div>

        <div style={{ border: "1px solid #ddd", borderRadius: 12, padding: 14, background: "#fafafa" }}>
          <h3>Location</h3>
          <div style={{ display: "flex", gap: 8, marginBottom: 10 }}>
            <input type="number" value={lat} onChange={(e) => setLat(Number(e.target.value))} step="0.0001" />
            <input type="number" value={lon} onChange={(e) => setLon(Number(e.target.value))} step="0.0001" />
          </div>
          <button
            onClick={runAnalysis}
            disabled={loading}
            style={{ padding: "10px 14px", borderRadius: 8, border: 0, background: "#0b57d0", color: "white" }}
          >
            {loading ? "Running AI Pipeline..." : "Analyze Flood Risk"}
          </button>
          {!!error && <p style={{ color: "#b42318" }}>{error}</p>}
          <p style={{ marginTop: 12, fontSize: 13 }}>
            Click anywhere on map to select coordinates.
          </p>
        </div>
      </section>

      {prediction && (
        <section style={{ marginTop: 16, border: "1px solid #ddd", borderRadius: 12, padding: 14 }}>
          <h2>AI Risk Output</h2>
          <p><b>Flood Probability:</b> {(prediction.flood_probability * 100).toFixed(1)}%</p>
          <p><b>Risk Level:</b> {prediction.risk_level}</p>
          <p><b>Satellite Source:</b> {prediction.satellite_source}</p>
          <p><b>BiLSTM 30-day Trend:</b> {(Number(prediction.trend?.trend_risk_score ?? 0) * 100).toFixed(1)}%</p>
          <p><b>Risk Grid Points:</b> {riskFeatures}</p>
          <pre style={{ background: "#101828", color: "#d1e9ff", borderRadius: 8, padding: 10 }}>
            {JSON.stringify(prediction.contributing_factors, null, 2)}
          </pre>
        </section>
      )}

      {prediction?.segmented_overlay_base64 && (
        <section style={{ marginTop: 16, border: "1px solid #ddd", borderRadius: 12, padding: 14 }}>
          <h2>Segmented Satellite Preview</h2>
          <img
            src={`data:image/png;base64,${prediction.segmented_overlay_base64}`}
            alt="Segmented satellite overlay"
            style={{ width: "100%", maxWidth: 620, borderRadius: 8, border: "1px solid #d0d5dd" }}
          />
        </section>
      )}

      {weather && (
        <section style={{ marginTop: 16, border: "1px solid #ddd", borderRadius: 12, padding: 14 }}>
          <h2>Weather and Elevation</h2>
          <p><b>Elevation:</b> {weather.elevation_m} m</p>
          <p><b>Below Sea Level:</b> {weather.is_below_sea_level ? "Yes" : "No"}</p>
          <pre style={{ background: "#f2f4f7", borderRadius: 8, padding: 10 }}>
            {JSON.stringify(weather.current, null, 2)}
          </pre>
        </section>
      )}
    </main>
  );
}

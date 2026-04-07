import asyncio
import base64
import os
from io import BytesIO
from math import cos, log, pi, radians, tan
from typing import Dict, Tuple

import httpx
import numpy as np
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
import torch

_MODEL_ID = "facebook/mask2former-swin-large-ade-semantic"
_processor = None
_model = None


def _latlon_to_tile(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
    lat_rad = radians(lat)
    n = 2.0**zoom
    x_tile = int((lon + 180.0) / 360.0 * n)
    y_tile = int((1.0 - log(tan(lat_rad) + (1 / cos(lat_rad))) / pi) / 2.0 * n)
    return x_tile, y_tile


def _load_model() -> Tuple[AutoImageProcessor, Mask2FormerForUniversalSegmentation]:
    global _processor, _model
    if _processor is None or _model is None:
        _processor = AutoImageProcessor.from_pretrained(_MODEL_ID)
        _model = Mask2FormerForUniversalSegmentation.from_pretrained(_MODEL_ID)
        _model.eval()
    return _processor, _model


async def fetch_satellite_tile(lat: float, lon: float, zoom: int = 14) -> Image.Image:
    x_tile, y_tile = _latlon_to_tile(lat, lon, zoom)
    url = (
        "https://services.arcgisonline.com/ArcGIS/rest/services/"
        f"World_Imagery/MapServer/tile/{zoom}/{y_tile}/{x_tile}"
    )
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(url)
        response.raise_for_status()
    return Image.open(BytesIO(response.content)).convert("RGB")


async def _sentinelhub_access_token() -> str:
    client_id = os.getenv("SENTINELHUB_CLIENT_ID", "").strip()
    client_secret = os.getenv("SENTINELHUB_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuntimeError("Sentinel Hub credentials not configured")

    async with httpx.AsyncClient(timeout=20) as client:
        token_res = await client.post(
            "https://services.sentinel-hub.com/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
        )
        token_res.raise_for_status()
        return token_res.json()["access_token"]


async def fetch_sentinel2_image(lat: float, lon: float) -> Image.Image:
    token = await _sentinelhub_access_token()
    bbox_delta = 0.01
    bbox = [lon - bbox_delta, lat - bbox_delta, lon + bbox_delta, lat + bbox_delta]

    payload = {
        "input": {
            "bounds": {"bbox": bbox, "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"}},
            "data": [{"type": "sentinel-2-l2a"}],
        },
        "output": {"width": 512, "height": 512, "responses": [{"identifier": "default", "format": {"type": "image/png"}}]},
        "evalscript": """
            //VERSION=3
            function setup() {
              return {
                input: [{bands: ["B04", "B03", "B02"]}],
                output: {bands: 3}
              };
            }
            function evaluatePixel(sample) {
              return [2.5 * sample.B04, 2.5 * sample.B03, 2.5 * sample.B02];
            }
        """,
    }

    async with httpx.AsyncClient(timeout=30) as client:
        res = await client.post(
            "https://services.sentinel-hub.com/api/v1/process",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
        res.raise_for_status()
    return Image.open(BytesIO(res.content)).convert("RGB")


def _build_overlay(image: Image.Image, water_mask: np.ndarray) -> str:
    base = image.convert("RGBA")
    overlay = np.zeros((water_mask.shape[0], water_mask.shape[1], 4), dtype=np.uint8)
    overlay[water_mask] = np.array([0, 180, 255, 110], dtype=np.uint8)
    overlay_img = Image.fromarray(overlay, mode="RGBA")
    blended = Image.alpha_composite(base, overlay_img)
    buf = BytesIO()
    blended.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _segment_water_ratio(image: Image.Image) -> Dict[str, float]:
    processor, model = _load_model()
    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():
        outputs = model(**inputs)

    segmentation = processor.post_process_semantic_segmentation(
        outputs, target_sizes=[image.size[::-1]]
    )[0]
    seg_np = segmentation.cpu().numpy()

    id2label = model.config.id2label
    water_like_ids = []
    for k, v in id2label.items():
        label = str(v).lower()
        if "water" in label or "sea" in label or "river" in label or "lake" in label:
            water_like_ids.append(int(k))

    if not water_like_ids:
        return {"water_ratio": 0.0, "model_confidence": 0.0}

    water_mask = np.isin(seg_np, water_like_ids)
    water_ratio = float(water_mask.sum() / water_mask.size)
    overlay_b64 = _build_overlay(image, water_mask)

    return {
        "water_ratio": round(water_ratio, 4),
        "model_confidence": 0.8,
        "segmented_overlay_base64": overlay_b64,
    }


async def analyze_satellite_flood_signal(lat: float, lon: float) -> Dict[str, float]:
    source = "sentinel2"
    try:
        image = await fetch_sentinel2_image(lat, lon)
    except Exception:
        source = "arcgis-fallback"
        image = await fetch_satellite_tile(lat, lon)

    output = await asyncio.to_thread(_segment_water_ratio, image)
    output["satellite_source"] = source
    return output

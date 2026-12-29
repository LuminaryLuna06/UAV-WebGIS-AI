"""
Folium Map Builder: Generates interactive geospatial maps inside Jupyter notebooks.
"""

import json
from pathlib import Path
from typing import Optional, Union, Dict, Any

import folium
import pyproj
import rasterio


def get_cog_bounds_wgs84(cog_path: str):
    """Calculates [min_lat, min_lon, max_lat, max_lon] in EPSG:4326 for a given raster."""
    with rasterio.open(cog_path) as src:
        bounds = src.bounds
        crs_str = str(src.crs)

        if "4326" in crs_str:
            return bounds.bottom, bounds.left, bounds.top, bounds.right

        transformer = pyproj.Transformer.from_crs(crs_str, "EPSG:4326", always_xy=True)
        min_lon, min_lat = transformer.transform(bounds.left, bounds.bottom)
        max_lon, max_lat = transformer.transform(bounds.right, bounds.top)
        return min_lat, min_lon, max_lat, max_lon


def create_folium_map(
    cog_path: str,
    geojson_data: Optional[Union[str, Dict[str, Any]]] = None,
    titiler_port: int = 8000,
    titiler_host: str = "127.0.0.1",
    zoom_start: int = 18,
) -> folium.Map:
    """
    Constructs an interactive Folium map overlaying TiTiler dynamic tiles
    and YOLO GeoJSON bounding box detections.
    """
    cog_p = Path(cog_path).resolve()
    if not cog_p.exists():
        raise FileNotFoundError(f"COG file not found: {cog_path}")

    min_lat, min_lon, max_lat, max_lon = get_cog_bounds_wgs84(str(cog_p))
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # 1. Base Map
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom_start,
        max_zoom=24,
        tiles=None,
    )

    # Base OSM TileLayer
    folium.TileLayer(
        tiles="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="© OpenStreetMap contributors",
        name="OpenStreetMap",
        max_zoom=24,
    ).add_to(m)

    # 2. TiTiler Raster Overlay
    titiler_url = f"http://{titiler_host}:{titiler_port}/cog/tiles/WebMercatorQuad/{{z}}/{{x}}/{{y}}.png?url={cog_p}"
    folium.TileLayer(
        tiles=titiler_url,
        attr="WebODM Orthophoto",
        name="Ảnh trực giao UAV (TiTiler)",
        overlay=True,
        control=True,
        max_zoom=24,
    ).add_to(m)

    # 3. GeoJSON Vector Overlay
    features_data = None
    if isinstance(geojson_data, str) and Path(geojson_data).exists():
        with open(geojson_data, "r", encoding="utf-8") as f:
            features_data = json.load(f)
    elif isinstance(geojson_data, dict):
        features_data = geojson_data

    if features_data and features_data.get("features"):
        has_angle = any(
            "angle_deg" in (ft.get("properties") or {})
            for ft in features_data["features"]
        )
        popup_fields = ["id", "class", "confidence"]
        popup_aliases = ["Mã ID:", "Phân loại:", "Độ tin cậy (%):"]
        if has_angle:
            popup_fields.append("angle_deg")
            popup_aliases.append("Hướng trục (°):")
        popup_fields.extend(["center_lon", "center_lat"])
        popup_aliases.extend(["Kinh độ:", "Vĩ độ:"])

        folium.GeoJson(
            features_data,
            name=f"YOLO Detections ({len(features_data['features'])} vật thể)",
            style_function=lambda x: {
                "color": "#ff1744",
                "weight": 2.5,
                "fillColor": "#ff1744",
                "fillOpacity": 0.15,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["id", "class", "confidence"],
                aliases=["ID:", "Đối tượng:", "Độ tin cậy (%):"],
            ),
            popup=folium.GeoJsonPopup(
                fields=popup_fields,
                aliases=popup_aliases,
            ),
        ).add_to(m)

    # Auto-fit bounds
    m.fit_bounds([[min_lat, min_lon], [max_lat, max_lon]])
    folium.LayerControl(position="topright", collapsed=False).add_to(m)

    return m

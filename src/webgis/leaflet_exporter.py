"""
Leaflet HTML Exporter: Generates a standalone, modern, responsive WebGIS application
with Leaflet JS, TiTiler dynamic tile layer, and YOLO GeoJSON overlay.
"""

import json
from pathlib import Path
from typing import Optional, Union, Dict, Any

from .folium_map import get_cog_bounds_wgs84


def export_leaflet_html(
    cog_path: str,
    geojson_data: Optional[Union[str, Dict[str, Any]]] = None,
    output_html: str = "webmap.html",
    titiler_port: int = 8000,
    titiler_host: str = "127.0.0.1",
    title: str = "🛰️ UAV GeoAI WebMap",
) -> str:
    """
    Exports a production-ready, standalone HTML5 Webmap using pure Leaflet JS.
    """
    cog_p = Path(cog_path).resolve()
    if not cog_p.exists():
        raise FileNotFoundError(f"COG file not found: {cog_path}")

    min_lat, min_lon, max_lat, max_lon = get_cog_bounds_wgs84(str(cog_p))
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2

    # Parse GeoJSON
    features_json = {"type": "FeatureCollection", "features": []}
    if isinstance(geojson_data, str) and Path(geojson_data).exists():
        with open(geojson_data, "r", encoding="utf-8") as f:
            features_json = json.load(f)
    elif isinstance(geojson_data, dict):
        features_json = geojson_data

    feature_count = len(features_json.get("features", []))
    titiler_url = f"http://{titiler_host}:{titiler_port}/cog/tiles/WebMercatorQuad/{{z}}/{{x}}/{{y}}.png?url={cog_p}"

    html_content = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - Leaflet JS & TiTiler</title>
    <!-- Leaflet CSS -->
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <style>
        body, html {{
            margin: 0; padding: 0; height: 100%; width: 100%;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background: #1e1e24;
        }}
        #map {{ height: 100%; width: 100%; z-index: 1; }}
        .info-panel {{
            position: absolute; top: 16px; left: 60px; z-index: 1000;
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(8px);
            padding: 14px 20px;
            border-radius: 10px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
            max-width: 340px;
            border: 1px solid rgba(0,0,0,0.08);
        }}
        .info-panel h3 {{ margin: 0 0 8px 0; font-size: 17px; color: #1a73e8; display: flex; align-items: center; gap: 6px; }}
        .info-panel p {{ margin: 5px 0; font-size: 13px; color: #444; }}
        .badge {{ background: #e8f0fe; color: #1967d2; padding: 2px 8px; border-radius: 12px; font-weight: 600; font-size: 12px; }}
        .status-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #00c853; margin-right: 4px; }}
        .popup-card {{ font-size: 13px; line-height: 1.5; color: #222; }}
        .popup-card b.title {{ color: #d50000; font-size: 14px; text-transform: uppercase; }}
    </style>
</head>
<body>
    <div class="info-panel">
        <h3>🛰️ UAV GeoAI WebMap</h3>
        <p><span class="status-dot"></span><b>Tile Server:</b> TiTiler (Port {titiler_port})</p>
        <p>• <b>Raster COG:</b> <code>{cog_p.name}</code></p>
        <p>• <b>Phát hiện AI:</b> <span class="badge">{feature_count} đối tượng</span></p>
        <p>• <b>Phạm vi:</b> [{min_lat:.5f}, {min_lon:.5f}] ➔ [{max_lat:.5f}, {max_lon:.5f}]</p>
    </div>
    
    <div id="map"></div>

    <!-- Leaflet JavaScript -->
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        // 1. Khởi tạo bản đồ
        const map = L.map('map', {{
            maxZoom: 24,
            zoomControl: true
        }}).setView([{center_lat}, {center_lon}], 18);

        // 2. Lớp nền OpenStreetMap
        const osmLayer = L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            maxZoom: 24,
            attribution: '© OpenStreetMap contributors'
        }}).addTo(map);

        // 3. Lớp ảnh trực giao UAV từ TiTiler
        const titilerUrl = '{titiler_url}';
        const orthoLayer = L.tileLayer(titilerUrl, {{
            maxZoom: 24,
            attribution: 'WebODM Orthophoto'
        }}).addTo(map);

        // 4. Lớp Bounding Box GeoJSON từ YOLO
        const geojsonData = {json.dumps(features_json)};

        const yoloLayer = L.geoJSON(geojsonData, {{
            style: {{
                color: '#ff1744',
                weight: 2,
                opacity: 0.9,
                fillColor: '#ff1744',
                fillOpacity: 0.15
            }},
            onEachFeature: function(feature, layer) {{
                const p = feature.properties;
                const angleRow = (p.angle_deg !== undefined && p.angle_deg !== null)
                    ? `<b>Hướng trục (OBB):</b> ${{p.angle_deg}}°<br>`
                    : '';
                layer.bindPopup(`
                    <div class="popup-card">
                        <b class="title">Đối tượng: ${{p.class}}</b><br>
                        <b>Mã ID:</b> #${{p.id}}<br>
                        <b>Độ tin cậy:</b> ${{p.confidence}}%<br>
                        ${{angleRow}}
                        <b>Tọa độ tâm:</b> ${{p.center_lat}}°, ${{p.center_lon}}°
                    </div>
                `);
            }}
        }}).addTo(map);

        // 5. Điều khiển bật/tắt lớp bản đồ (Layer Control)
        const baseMaps = {{ "OpenStreetMap": osmLayer }};
        const overlayMaps = {{
            "Ảnh trực giao UAV (COG)": orthoLayer,
            "YOLO Detections": yoloLayer
        }};
        L.control.layers(baseMaps, overlayMaps, {{ collapsed: false, position: 'topright' }}).addTo(map);

        // 6. Cân chỉnh khung nhìn ôm trọn ảnh trực giao
        map.fitBounds([[{min_lat}, {min_lon}], [{max_lat}, {max_lon}]]);
    </script>
</body>
</html>
"""

    out_p = Path(output_html).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with open(out_p, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"✅ Đã xuất ứng dụng Webmap độc lập ra: {out_p}")
    return str(out_p)

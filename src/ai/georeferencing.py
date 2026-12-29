"""
Georeferencing Module: Converts image pixel bounding boxes to geospatial coordinates (WGS84 EPSG:4326)
and exports standard GeoJSON.
"""

import json
import math
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional

import pyproj
from rasterio.transform import Affine


class CoordinateTransformer:
    """Handles Affine transformation from Pixel space to Geographic (WGS84) space."""

    def __init__(self, src_crs_str: str, transform: Affine):
        self.transform = transform
        self.src_crs_str = src_crs_str
        self.is_wgs84 = "4326" in str(src_crs_str)
        if not self.is_wgs84:
            self.transformer = pyproj.Transformer.from_crs(src_crs_str, "EPSG:4326", always_xy=True)
        else:
            self.transformer = None

    def pixel_to_projected(self, px: float, py: float) -> Tuple[float, float]:
        """Converts pixel coordinate (px, py) to Projected CRS (e.g. UTM Easting, Northing)."""
        x_proj, y_proj = self.transform @ (px, py)
        return x_proj, y_proj

    def projected_to_wgs84(self, x_proj: float, y_proj: float) -> Tuple[float, float]:
        """Converts Projected coordinates to WGS84 (Lon, Lat)."""
        if self.is_wgs84 or self.transformer is None:
            return x_proj, y_proj
        lon, lat = self.transformer.transform(x_proj, y_proj)
        return lon, lat

    def pixel_to_wgs84(self, px: float, py: float) -> Tuple[float, float]:
        """Directly transforms pixel (px, py) to (Lon, Lat)."""
        x_proj, y_proj = self.pixel_to_projected(px, py)
        return self.projected_to_wgs84(x_proj, y_proj)

    def polygon_to_geojson_polygon(
        self,
        corners_px: List[Tuple[float, float]],
    ) -> List[List[float]]:
        """
        Converts ordered pixel polygon corners (HBB or OBB) to a closed GeoJSON Polygon [[lon, lat], ...].
        """
        if not corners_px:
            return []

        ring = list(corners_px)
        if ring[0] != ring[-1]:
            ring.append(ring[0])

        coords_wgs84 = []
        for px, py in ring:
            lon, lat = self.pixel_to_wgs84(px, py)
            coords_wgs84.append([round(lon, 7), round(lat, 7)])

        return coords_wgs84

    def bbox_to_geojson_polygon(
        self,
        gx1: float,
        gy1: float,
        gx2: float,
        gy2: float,
    ) -> List[List[float]]:
        """
        Converts 4 corners of global pixel bounding box to a closed GeoJSON Polygon [[lon, lat], ...].
        """
        corners_px = [
            (gx1, gy1),  # Top-left
            (gx2, gy1),  # Top-right
            (gx2, gy2),  # Bottom-right
            (gx1, gy2),  # Bottom-left
        ]
        return self.polygon_to_geojson_polygon(corners_px)

    def compute_orientation_deg(
        self,
        corners_px: List[Tuple[float, float]],
    ) -> float:
        """
        Computes the vehicle/object longitudinal axis bearing in degrees [0, 180)
        clockwise from geographic North in the projected CRS.
        """
        if len(corners_px) < 4:
            return 0.0

        proj_pts = [self.pixel_to_projected(px, py) for px, py in corners_px[:4]]
        best_len_sq = -1.0
        best_dx, best_dy = 0.0, 1.0
        for i in range(4):
            x1, y1 = proj_pts[i]
            x2, y2 = proj_pts[(i + 1) % 4]
            dx = x2 - x1
            dy = y2 - y1
            len_sq = dx * dx + dy * dy
            if len_sq > best_len_sq:
                best_len_sq = len_sq
                best_dx, best_dy = dx, dy

        if best_len_sq <= 0:
            return 0.0
        return round(math.degrees(math.atan2(best_dx, best_dy)) % 180.0, 1)


def create_geojson_feature(
    feature_id: int,
    polygon_coords: List[List[float]],
    class_name: str,
    confidence: float,
    bbox_pixel: Tuple[float, float, float, float],
    angle_deg: Optional[float] = None,
    obb_corners_pixel: Optional[List[Tuple[float, float]]] = None,
) -> Dict[str, Any]:
    """Builds a single GeoJSON Feature dictionary."""
    lons = [c[0] for c in polygon_coords[:-1]]
    lats = [c[1] for c in polygon_coords[:-1]]
    center_lon = round(sum(lons) / len(lons), 7)
    center_lat = round(sum(lats) / len(lats), 7)

    properties: Dict[str, Any] = {
        "id": feature_id,
        "class": class_name,
        "confidence": round(float(confidence) * 100, 1),
        "center_lon": center_lon,
        "center_lat": center_lat,
        "bbox_pixel": [round(v, 1) for v in bbox_pixel],
    }
    if angle_deg is not None:
        properties["is_obb"] = True
        properties["angle_deg"] = round(float(angle_deg), 1)
    if obb_corners_pixel is not None:
        properties["obb_corners_pixel"] = [
            [round(float(px), 1), round(float(py), 1)] for px, py in obb_corners_pixel[:4]
        ]

    return {
        "type": "Feature",
        "id": feature_id,
        "geometry": {
            "type": "Polygon",
            "coordinates": [polygon_coords],
        },
        "properties": properties,
    }


def save_geojson(features: List[Dict[str, Any]], output_path: str) -> str:
    """Saves features to a standard GeoJSON FeatureCollection."""
    geojson_data = {
        "type": "FeatureCollection",
        "crs": {
            "type": "name",
            "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"},
        },
        "features": features,
    }

    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(geojson_data, f, indent=2, ensure_ascii=False)

    return str(out_p)

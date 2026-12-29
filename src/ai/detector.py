"""
YOLO Sliding Window Detector: Performs object detection on large UAV GeoTIFFs
using sliding window tiling to preserve high-resolution spatial details.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
import rasterio
from rasterio.windows import Window
from shapely.geometry import Polygon
from ultralytics import YOLO

from .georeferencing import (
    CoordinateTransformer,
    create_geojson_feature,
    save_geojson,
)


@dataclass
class DetectionCandidate:
    """Unified detection candidate supporting both HBB and rotated OBB geometries."""

    corners_px: List[Tuple[float, float]]
    bbox_px: Tuple[float, float, float, float]
    score: float
    class_name: str
    is_obb: bool = False
    angle_deg: Optional[float] = None


def _aabb_iou(
    box_a: Tuple[float, float, float, float],
    box_b: Tuple[float, float, float, float],
) -> float:
    """Computes Axis-Aligned Bounding Box IoU for two (x1, y1, x2, y2) boxes."""
    x1_a, y1_a, x2_a, y2_a = box_a
    x1_b, y1_b, x2_b, y2_b = box_b

    xx1 = max(x1_a, x1_b)
    yy1 = max(y1_a, y1_b)
    xx2 = min(x2_a, x2_b)
    yy2 = min(y2_a, y2_b)

    w = max(0.0, xx2 - xx1)
    h = max(0.0, yy2 - yy1)
    inter = w * h
    if inter <= 0.0:
        return 0.0

    area_a = max(0.0, x2_a - x1_a) * max(0.0, y2_a - y1_a)
    area_b = max(0.0, x2_b - x1_b) * max(0.0, y2_b - y1_b)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _polygon_iou(poly_a: Polygon, poly_b: Polygon) -> float:
    """Computes polygon IoU for rotated/arbitrary detection boxes."""
    if not poly_a.is_valid:
        poly_a = poly_a.buffer(0)
    if not poly_b.is_valid:
        poly_b = poly_b.buffer(0)
    inter = poly_a.intersection(poly_b).area
    if inter <= 0.0:
        return 0.0
    union = poly_a.area + poly_b.area - inter
    return inter / union if union > 0 else 0.0


def nms_boxes(
    boxes: List[Tuple[float, float, float, float, float, str]],
    iou_threshold: float = 0.45,
) -> List[Tuple[float, float, float, float, float, str]]:
    """
    Performs standard Non-Maximum Suppression (NMS) on global bounding boxes
    [gx1, gy1, gx2, gy2, score, class_name].
    """
    if not boxes:
        return []

    boxes = sorted(boxes, key=lambda b: b[4], reverse=True)
    kept = []

    while boxes:
        current = boxes.pop(0)
        kept.append(current)

        box_a = current[:4]
        cls_a = current[5]

        remaining = []
        for candidate in boxes:
            if cls_a != candidate[5]:
                remaining.append(candidate)
                continue

            if _aabb_iou(box_a, candidate[:4]) < iou_threshold:
                remaining.append(candidate)

        boxes = remaining

    return kept


def nms_rotated_detections(
    detections: List[DetectionCandidate],
    iou_threshold: float = 0.45,
) -> List[DetectionCandidate]:
    """
    Performs class-aware NMS supporting both rotated OBB polygons and axis-aligned HBBs.
    Uses a fast AABB overlap guard before exact Shapely polygon IoU calculation.
    """
    if not detections:
        return []

    ordered = sorted(detections, key=lambda d: d.score, reverse=True)
    polygons = [Polygon(d.corners_px) for d in ordered]
    paired = list(zip(ordered, polygons))
    kept: List[DetectionCandidate] = []

    while paired:
        curr_det, curr_poly = paired.pop(0)
        kept.append(curr_det)
        ax1, ay1, ax2, ay2 = curr_det.bbox_px

        remaining = []
        for cand_det, cand_poly in paired:
            if curr_det.class_name != cand_det.class_name:
                remaining.append((cand_det, cand_poly))
                continue

            bx1, by1, bx2, by2 = cand_det.bbox_px
            if ax2 <= bx1 or bx2 <= ax1 or ay2 <= by1 or by2 <= ay1:
                remaining.append((cand_det, cand_poly))
                continue

            iou = (
                _polygon_iou(curr_poly, cand_poly)
                if (curr_det.is_obb or cand_det.is_obb)
                else _aabb_iou(curr_det.bbox_px, cand_det.bbox_px)
            )
            if iou < iou_threshold:
                remaining.append((cand_det, cand_poly))

        paired = remaining

    return kept


class YOLOSlidingDetector:
    """Sliding window object detection engine for UAV GeoTIFF orthomosaics."""

    def __init__(
        self,
        model_path: str = "weights/dronevehicle_yolo11x_obb.pt",
        conf_thresh: float = 0.25,
        iou_thresh: float = 0.45,
        device: Optional[str] = None,
    ):
        resolved_path = Path(model_path)
        if not resolved_path.exists():
            repo_candidate = Path(__file__).resolve().parents[2] / model_path
            if repo_candidate.exists():
                resolved_path = repo_candidate

        self.model_path = str(resolved_path) if resolved_path.exists() else model_path
        self.conf_thresh = conf_thresh
        self.iou_thresh = iou_thresh
        self.device = device
        print(f"🧠 Đang nạp mô hình YOLO từ: {self.model_path}...")
        self.model = YOLO(self.model_path)

    def _extract_tile_detections(
        self,
        result: Any,
        x_offset: int,
        y_offset: int,
        target_classes: Optional[List[int]],
        transformer: CoordinateTransformer,
    ) -> List[DetectionCandidate]:
        """Extracts OBB or HBB detections from a single tile prediction."""
        candidates: List[DetectionCandidate] = []

        if getattr(result, "obb", None) is not None and len(result.obb) > 0:
            for obb in result.obb:
                cls_id = int(obb.cls[0])
                if target_classes is not None and cls_id not in target_classes:
                    continue
                conf = float(obb.conf[0])
                cls_name = self.model.names.get(cls_id, str(cls_id))
                corners = obb.xyxyxyxy[0].cpu().numpy()
                corners_px = [
                    (float(x_offset + px), float(y_offset + py)) for px, py in corners
                ]
                xs = [p[0] for p in corners_px]
                ys = [p[1] for p in corners_px]
                bbox_px = (min(xs), min(ys), max(xs), max(ys))
                angle_deg = transformer.compute_orientation_deg(corners_px)
                candidates.append(
                    DetectionCandidate(
                        corners_px=corners_px,
                        bbox_px=bbox_px,
                        score=conf,
                        class_name=cls_name,
                        is_obb=True,
                        angle_deg=angle_deg,
                    )
                )
            return candidates

        if getattr(result, "boxes", None) is not None and len(result.boxes) > 0:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                if target_classes is not None and cls_id not in target_classes:
                    continue
                bx1, by1, bx2, by2 = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                cls_name = self.model.names.get(cls_id, str(cls_id))
                gx1, gy1 = float(x_offset + bx1), float(y_offset + by1)
                gx2, gy2 = float(x_offset + bx2), float(y_offset + by2)
                corners_px = [(gx1, gy1), (gx2, gy1), (gx2, gy2), (gx1, gy2)]
                candidates.append(
                    DetectionCandidate(
                        corners_px=corners_px,
                        bbox_px=(gx1, gy1, gx2, gy2),
                        score=conf,
                        class_name=cls_name,
                        is_obb=False,
                        angle_deg=None,
                    )
                )

        return candidates

    def detect(
        self,
        raster_path: str,
        window_size: int = 1024,
        stride: int = 800,
        target_classes: Optional[List[int]] = None,
        output_geojson: Optional[str] = None,
        progress_callback: Optional[Any] = None,
        imgsz: Optional[int] = 640,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Runs sliding window inference on a large raster file and georeferences detections.
        Supports both oriented bounding boxes (OBB) and horizontal bounding boxes (HBB).
        """
        r_path = Path(raster_path).resolve()
        if not r_path.exists():
            raise FileNotFoundError(f"Raster file not found: {raster_path}")

        raw_candidates: List[DetectionCandidate] = []

        with rasterio.open(r_path) as src:
            width = src.width
            height = src.height
            crs_str = str(src.crs)
            transform = src.transform
            band_count = src.count

            transformer = CoordinateTransformer(crs_str, transform)

            x_steps = list(range(0, width, stride))
            y_steps = list(range(0, height, stride))
            total_windows = len(x_steps) * len(y_steps)

            print(f"🔍 Bắt đầu Tiling Inference trên ảnh {width}x{height} px...")
            print(f"   Kích thước cửa sổ: {window_size}x{window_size}, Bước trượt: {stride} px ({total_windows} tiles)")

            processed = 0
            skipped = 0

            for y in y_steps:
                for x in x_steps:
                    w_actual = min(window_size, width - x)
                    h_actual = min(window_size, height - y)

                    if w_actual < 64 or h_actual < 64:
                        continue

                    # Read only the window block directly from disk (Memory Efficient)
                    win = Window(x, y, w_actual, h_actual)
                    tile_bands = src.read(window=win)

                    # Check if tile has valid RGB content (skip empty/nodata border tiles)
                    if tile_bands.size == 0 or np.all(tile_bands == 0):
                        skipped += 1
                        continue

                    # Convert to HWC RGB uint8
                    if band_count >= 3:
                        tile_rgb = np.transpose(tile_bands[:3], (1, 2, 0))
                    else:
                        tile_rgb = np.stack([tile_bands[0]] * 3, axis=-1)

                    if tile_rgb.dtype != np.uint8:
                        tile_rgb = (tile_rgb / tile_rgb.max() * 255).astype(np.uint8) if tile_rgb.max() > 0 else tile_rgb.astype(np.uint8)

                    # Check mean brightness to skip black margins
                    if tile_rgb.mean() < 5:
                        skipped += 1
                        continue

                    predict_kwargs: Dict[str, Any] = {
                        "source": tile_rgb,
                        "conf": self.conf_thresh,
                        "iou": self.iou_thresh,
                        "classes": target_classes,
                        "device": self.device,
                        "verbose": False,
                    }
                    if imgsz is not None:
                        predict_kwargs["imgsz"] = imgsz

                    results = self.model.predict(**predict_kwargs)

                    for r in results:
                        raw_candidates.extend(
                            self._extract_tile_detections(
                                result=r,
                                x_offset=x,
                                y_offset=y,
                                target_classes=target_classes,
                                transformer=transformer,
                            )
                        )

                    processed += 1
                    if progress_callback:
                        progress_callback(processed, total_windows)

            print(f"📊 Đã xử lý {processed} tiles ({skipped} tiles viền trống bỏ qua).")
            print(f"   Tổng số bounding boxes thô phát hiện: {len(raw_candidates)}")

            # Global polygon/box NMS deduplication across tile boundaries
            filtered_detections = nms_rotated_detections(
                raw_candidates, iou_threshold=self.iou_thresh
            )
            print(f"✅ Sau khi áp dụng NMS khử trùng lặp: {len(filtered_detections)} vật thể duy nhất.")

            # Georeference to GeoJSON features
            features = []
            obb_count = 0
            for idx, det in enumerate(filtered_detections, start=1):
                poly_coords = transformer.polygon_to_geojson_polygon(det.corners_px)
                if det.is_obb:
                    obb_count += 1
                feat = create_geojson_feature(
                    feature_id=idx,
                    polygon_coords=poly_coords,
                    class_name=det.class_name,
                    confidence=det.score,
                    bbox_pixel=det.bbox_px,
                    angle_deg=det.angle_deg,
                    obb_corners_pixel=det.corners_px if det.is_obb else None,
                )
                features.append(feat)

            if output_geojson:
                save_geojson(features, output_geojson)
                print(f"💾 Đã lưu kết quả GeoJSON: {output_geojson}")

            summary = {
                "raster": str(r_path),
                "total_tiles": total_windows,
                "processed_tiles": processed,
                "skipped_tiles": skipped,
                "raw_detections": len(raw_candidates),
                "final_detections": len(features),
                "obb_detections": obb_count,
            }

            return features, summary

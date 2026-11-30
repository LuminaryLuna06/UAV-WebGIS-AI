"""
YOLO Sliding Window Detector: Performs object detection on large UAV GeoTIFFs
using sliding window tiling to preserve high-resolution spatial details.
"""

from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
import rasterio
from rasterio.windows import Window
from ultralytics import YOLO

from .georeferencing import (
    CoordinateTransformer,
    create_geojson_feature,
    save_geojson,
)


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

        x1_a, y1_a, x2_a, y2_a, _, cls_a = current
        area_a = max(0, x2_a - x1_a) * max(0, y2_a - y1_a)

        remaining = []
        for candidate in boxes:
            x1_b, y1_b, x2_b, y2_b, _, cls_b = candidate

            # Only suppress if same class
            if cls_a != cls_b:
                remaining.append(candidate)
                continue

            xx1 = max(x1_a, x1_b)
            yy1 = max(y1_a, y1_b)
            xx2 = min(x2_a, x2_b)
            yy2 = min(y2_a, y2_b)

            w = max(0.0, xx2 - xx1)
            h = max(0.0, yy2 - yy1)
            inter = w * h
            area_b = max(0, x2_b - x1_b) * max(0, y2_b - y1_b)
            union = area_a + area_b - inter

            iou = inter / union if union > 0 else 0.0
            if iou < iou_threshold:
                remaining.append(candidate)

        boxes = remaining

    return kept


class YOLOSlidingDetector:
    """Sliding window object detection engine for UAV GeoTIFF orthomosaics."""

    def __init__(
        self,
        model_path: str = "weights/visdrone_yolo26s.pt",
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

    def detect(
        self,
        raster_path: str,
        window_size: int = 640,
        stride: int = 500,
        target_classes: Optional[List[int]] = None,
        output_geojson: Optional[str] = None,
        progress_callback: Optional[Any] = None,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Runs sliding window inference on a large raster file and georeferences detections.
        """
        r_path = Path(raster_path).resolve()
        if not r_path.exists():
            raise FileNotFoundError(f"Raster file not found: {raster_path}")

        raw_candidates: List[Tuple[float, float, float, float, float, str]] = []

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

                    # YOLO Inference
                    results = self.model.predict(
                        source=tile_rgb,
                        conf=self.conf_thresh,
                        iou=self.iou_thresh,
                        classes=target_classes,
                        device=self.device,
                        verbose=False,
                    )

                    for r in results:
                        for box in r.boxes:
                            bx1, by1, bx2, by2 = box.xyxy[0].tolist()
                            conf = float(box.conf[0])
                            cls_id = int(box.cls[0])
                            cls_name = self.model.names.get(cls_id, str(cls_id))

                            # Global pixel coordinates
                            gx1 = x + bx1
                            gy1 = y + by1
                            gx2 = x + bx2
                            gy2 = y + by2

                            raw_candidates.append((gx1, gy1, gx2, gy2, conf, cls_name))

                    processed += 1
                    if progress_callback:
                        progress_callback(processed, total_windows)

            print(f"📊 Đã xử lý {processed} tiles ({skipped} tiles viền trống bỏ qua).")
            print(f"   Tổng số bounding boxes thô phát hiện: {len(raw_candidates)}")

            # Global NMS deduplication across tile boundaries
            filtered_boxes = nms_boxes(raw_candidates, iou_threshold=self.iou_thresh)
            print(f"✅ Sau khi áp dụng NMS khử trùng lặp: {len(filtered_boxes)} vật thể duy nhất.")

            # Georeference to GeoJSON features
            features = []
            for idx, (gx1, gy1, gx2, gy2, conf, cls_name) in enumerate(filtered_boxes, start=1):
                poly_coords = transformer.bbox_to_geojson_polygon(gx1, gy1, gx2, gy2)
                feat = create_geojson_feature(
                    feature_id=idx,
                    polygon_coords=poly_coords,
                    class_name=cls_name,
                    confidence=conf,
                    bbox_pixel=(gx1, gy1, gx2, gy2),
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
            }

            return features, summary

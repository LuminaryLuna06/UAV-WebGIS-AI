"""
Unit tests for UAV-WebGIS-AI pipeline.
"""

import unittest
from rasterio.transform import Affine

from src.config import PipelineConfig
from src.ai.georeferencing import CoordinateTransformer, create_geojson_feature
from src.ai.detector import DetectionCandidate, nms_boxes, nms_rotated_detections


class TestUAVPipeline(unittest.TestCase):

    def test_config_paths(self):
        cfg = PipelineConfig(dataset_dir="test_dataset")
        self.assertEqual(cfg.dataset_dir, "test_dataset")
        self.assertTrue(str(cfg.ortho_path).endswith("odm_orthophoto.tif"))
        self.assertTrue(str(cfg.cog_path).endswith("odm_orthophoto_cog.tif"))
        self.assertTrue(str(cfg.gcp_path).endswith("gcp_list.txt"))

    def test_coordinate_transformer(self):
        # Create an affine transform for UTM Zone 48N (e.g. Vietnam / Brighton etc.)
        # Pixel size 0.05m (5cm), top-left at (600000, 1100000)
        transform = Affine(0.05, 0.0, 600000.0, 0.0, -0.05, 1100000.0)
        transformer = CoordinateTransformer("EPSG:32648", transform)

        # Test pixel (0, 0)
        east, north = transformer.pixel_to_projected(0, 0)
        self.assertAlmostEqual(east, 600000.0)
        self.assertAlmostEqual(north, 1100000.0)

        # Test projected to WGS84
        lon, lat = transformer.projected_to_wgs84(east, north)
        self.assertTrue(100.0 <= lon <= 110.0)
        self.assertTrue(5.0 <= lat <= 15.0)

    def test_geojson_feature_structure(self):
        coords = [
            [106.1234, 10.5678],
            [106.1235, 10.5678],
            [106.1235, 10.5679],
            [106.1234, 10.5679],
            [106.1234, 10.5678],
        ]
        feat = create_geojson_feature(
            feature_id=1,
            polygon_coords=coords,
            class_name="car",
            confidence=0.88,
            bbox_pixel=(100.0, 100.0, 200.0, 200.0),
        )

        self.assertEqual(feat["type"], "Feature")
        self.assertEqual(feat["id"], 1)
        self.assertEqual(feat["properties"]["class"], "car")
        self.assertEqual(feat["properties"]["confidence"], 88.0)
        self.assertEqual(feat["geometry"]["type"], "Polygon")
        self.assertEqual(len(feat["geometry"]["coordinates"][0]), 5)

    def test_nms_boxes(self):
        # Two highly overlapping boxes for same class
        b1 = (100.0, 100.0, 200.0, 200.0, 0.90, "car")
        b2 = (102.0, 101.0, 199.0, 202.0, 0.85, "car")  # IoU is ~0.95
        b3 = (500.0, 500.0, 600.0, 600.0, 0.70, "car")  # Far away

        kept = nms_boxes([b1, b2, b3], iou_threshold=0.5)
        self.assertEqual(len(kept), 2)
        # Should keep b1 (highest score) and b3
        self.assertEqual(kept[0][4], 0.90)
        self.assertEqual(kept[1][4], 0.70)

    def test_obb_polygon_and_orientation(self):
        transform = Affine(0.05, 0.0, 600000.0, 0.0, -0.05, 1100000.0)
        transformer = CoordinateTransformer("EPSG:32648", transform)

        # Diagonal vehicle (~45 deg NE-SW, length ~100px, width ~40px)
        corners_px = [
            (100.0, 200.0),
            (170.7, 129.3),
            (199.0, 157.6),
            (128.3, 228.3),
        ]
        poly_wgs84 = transformer.polygon_to_geojson_polygon(corners_px)
        self.assertEqual(len(poly_wgs84), 5)
        self.assertEqual(poly_wgs84[0], poly_wgs84[-1])

        angle_deg = transformer.compute_orientation_deg(corners_px)
        self.assertTrue(40.0 <= angle_deg <= 50.0)

        feat = create_geojson_feature(
            feature_id=7,
            polygon_coords=poly_wgs84,
            class_name="vehicle",
            confidence=0.91,
            bbox_pixel=(100.0, 129.3, 199.0, 228.3),
            angle_deg=angle_deg,
            obb_corners_pixel=corners_px,
        )
        self.assertTrue(feat["properties"]["is_obb"])
        self.assertEqual(feat["properties"]["angle_deg"], angle_deg)
        self.assertEqual(len(feat["properties"]["obb_corners_pixel"]), 4)

    def test_nms_rotated_detections_keeps_parallel_diagonal_vehicles(self):
        # Two diagonal parallel cars whose AABBs overlap (>0.25) while rotated polygons do not intersect
        c1 = [(100.0, 100.0), (180.0, 180.0), (160.0, 200.0), (80.0, 120.0)]
        c2 = [(145.0, 95.0), (225.0, 175.0), (205.0, 195.0), (125.0, 115.0)]
        # Duplicate of c1 slightly shifted
        c1_dup = [(102.0, 101.0), (181.0, 181.0), (161.0, 201.0), (82.0, 121.0)]

        d1 = DetectionCandidate(c1, (80.0, 100.0, 180.0, 200.0), 0.92, "vehicle", is_obb=True, angle_deg=135.0)
        d2 = DetectionCandidate(c2, (125.0, 95.0, 225.0, 195.0), 0.88, "vehicle", is_obb=True, angle_deg=135.0)
        d3 = DetectionCandidate(c1_dup, (82.0, 101.0, 181.0, 201.0), 0.80, "vehicle", is_obb=True, angle_deg=135.0)

        kept = nms_rotated_detections([d1, d2, d3], iou_threshold=0.45)
        self.assertEqual(len(kept), 2)
        self.assertEqual(kept[0].score, 0.92)
        self.assertEqual(kept[1].score, 0.88)


if __name__ == "__main__":
    unittest.main()

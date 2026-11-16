"""
Unit tests for UAV-WebGIS-AI pipeline.
"""

import unittest
from rasterio.transform import Affine

from src.config import PipelineConfig
from src.ai.georeferencing import CoordinateTransformer, create_geojson_feature
from src.ai.detector import nms_boxes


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


if __name__ == "__main__":
    unittest.main()

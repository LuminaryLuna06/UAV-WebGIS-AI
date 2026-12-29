"""
Configuration module for UAV-WebGIS-AI pipeline.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, List


@dataclass
class PipelineConfig:
    """Master configuration for the UAV Geospatial AI pipeline."""

    # Dataset & File paths
    dataset_dir: str = "Aerial234"
    ortho_rel_path: str = "odm_orthophoto/odm_orthophoto.tif"
    cog_rel_path: str = "odm_orthophoto/odm_orthophoto_cog.tif"
    gcp_filename: str = "gcp_list.txt"
    output_geojson: str = "detections.geojson"
    output_webmap_html: str = "webmap.html"

    # ODM / Docker Settings
    docker_odm_image: str = "opendronemap/odm:latest"
    odm_end_with: str = "odm_orthophoto"
    odm_enable_cog: bool = True
    odm_enable_dsm: bool = True

    # TiTiler Tile Server Settings
    titiler_host: str = "127.0.0.1"
    titiler_port: int = 8000
    titiler_log_level: str = "warning"

    # YOLO AI Detection Settings
    model_path: str = "weights/dronevehicle_yolo11x_obb.pt"
    window_size: int = 1024
    stride: int = 800
    imgsz: Optional[int] = 640
    conf_threshold: float = 0.25
    iou_threshold: float = 0.45
    # Optional class filter (e.g. [3, 4, 5] for VisDrone car/van/truck; None for all classes)
    target_classes: Optional[List[int]] = None

    # COG Settings
    cog_blocksize: int = 256
    cog_compression: str = "DEFLATE"

    @property
    def ortho_path(self) -> Path:
        return Path(self.dataset_dir) / self.ortho_rel_path

    @property
    def cog_path(self) -> Path:
        return Path(self.dataset_dir) / self.cog_rel_path

    @property
    def gcp_path(self) -> Path:
        return Path(self.dataset_dir) / self.gcp_filename

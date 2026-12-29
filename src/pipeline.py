"""
Pipeline Orchestrator: Unified end-to-end execution of the UAV Geospatial AI pipeline.
"""

from pathlib import Path
from typing import Dict, Any, Optional

from .config import PipelineConfig
from .orthomosaic.odm_runner import check_dataset_status, ODMRunner
from .cog.converter import convert_to_cog, validate_cog, inspect_geotiff
from .server.titiler_server import TiTilerServer
from .ai.detector import YOLOSlidingDetector
from .webgis.leaflet_exporter import export_leaflet_html
from .webgis.folium_map import create_folium_map


class UAVPipeline:
    """Master orchestrator connecting all 5 stages of the UAV WebGIS & AI workflow."""

    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or PipelineConfig()
        self.server: Optional[TiTilerServer] = None
        self.detector: Optional[YOLOSlidingDetector] = None

    def step1_orthomosaic(self, run_if_missing: bool = False) -> Dict[str, Any]:
        """Stage 1: Verify raw images, GCP, and generate orthophoto if needed."""
        print("\n--- [Giai đoạn 1: Ghép ảnh trực giao WebODM] ---")
        status = check_dataset_status(self.config.dataset_dir)

        print(f"📁 Thư mục dataset: {status['dataset_dir']}")
        print(f"📷 Số lượng ảnh UAV: {status['image_count']}")
        if status['has_gcp']:
            print(f"🎯 Điểm khống chế mặt đất (GCP): {status['gcp_count']} điểm (Hệ: {status['gcp_crs']})")
        else:
            print(f"ℹ️ Không có file gcp_list.txt (Sử dụng GPS EXIF trực tiếp từ drone).")

        if status['ortho_exists']:
            print(f"✅ Ảnh trực giao GeoTIFF đã sẵn sàng: {status['ortho_path']} ({status['ortho_size_mb']:.2f} MB)")
            return status

        if run_if_missing:
            print("⏳ Bắt đầu dựng ảnh trực giao bằng ODM...")
            runner = ODMRunner(docker_image=self.config.docker_odm_image)
            ret = runner.run(
                dataset_dir=self.config.dataset_dir,
                end_with=self.config.odm_end_with,
                cog=self.config.odm_enable_cog,
                dsm=self.config.odm_enable_dsm,
            )
            if ret != 0:
                raise RuntimeError("Tiến trình ODM kết thúc với mã lỗi.")
            return check_dataset_status(self.config.dataset_dir)
        else:
            print(f"⚠️ Chưa có file {self.config.ortho_path}. Bạn có thể truyền --run-odm để tự động dựng qua Docker.")
            return status

    def step2_convert_cog(self, force: bool = False) -> str:
        """Stage 2: Optimize GeoTIFF to Cloud Optimized GeoTIFF (COG)."""
        print("\n--- [Giai đoạn 2: Tối ưu hóa Cloud Optimized GeoTIFF (COG)] ---")
        ortho_path = str(self.config.ortho_path.resolve())
        cog_path = str(self.config.cog_path.resolve())

        # If COG does not exist or force re-convert
        if not Path(cog_path).exists() or force:
            if not Path(ortho_path).exists():
                raise FileNotFoundError(f"Không tìm thấy ảnh gốc {ortho_path} để tạo COG.")
            cog_path = convert_to_cog(
                input_tif=ortho_path,
                output_cog=cog_path,
                blocksize=self.config.cog_blocksize,
                compression=self.config.cog_compression,
                overwrite=force,
            )
        else:
            print(f"✅ File COG đã sẵn sàng: {cog_path}")

        # Validate COG structure
        val = validate_cog(cog_path)
        print("🔍 Xác thực cấu trúc COG:")
        print(f"   • Tiled: {val['is_tiled']} (Block Shape: {val['block_shape']})")
        print(f"   • Overviews: {val['overview_factors']}")
        print(f"   • Kích thước: {val['size_mb']} MB")
        return cog_path

    def step3_start_server(self, background: bool = True) -> TiTilerServer:
        """Stage 3: Start TiTiler dynamic map tile server."""
        print("\n--- [Giai đoạn 3: Khởi chạy Dynamic Tile Server TiTiler] ---")
        self.server = TiTilerServer(
            host=self.config.titiler_host,
            port=self.config.titiler_port,
            log_level=self.config.titiler_log_level,
        )
        self.server.start(background=background)
        return self.server

    def step4_detect_ai(
        self,
        model_path: Optional[str] = None,
        output_geojson: Optional[str] = None,
    ) -> str:
        """Stage 4: Run YOLO sliding window inference and spatial georeferencing."""
        print("\n--- [Giai đoạn 4: Nhận diện đối tượng YOLO & Chuyển đổi tọa độ] ---")
        cog_path = str(self.config.cog_path.resolve())
        m_path = model_path or self.config.model_path
        out_geojson = output_geojson or self.config.output_geojson

        if self.detector is None or self.detector.model_path != m_path:
            self.detector = YOLOSlidingDetector(
                model_path=m_path,
                conf_thresh=self.config.conf_threshold,
                iou_thresh=self.config.iou_threshold,
            )

        features, summary = self.detector.detect(
            raster_path=cog_path,
            window_size=self.config.window_size,
            stride=self.config.stride,
            target_classes=self.config.target_classes,
            output_geojson=out_geojson,
            imgsz=self.config.imgsz,
        )

        print(f"🎯 Hoàn thành phát hiện {len(features)} đối tượng không gian.")
        return out_geojson

    def step5_export_webmap(
        self,
        output_html: Optional[str] = None,
        geojson_path: Optional[str] = None,
    ) -> str:
        """Stage 5: Generate standalone Leaflet HTML web application."""
        print("\n--- [Giai đoạn 5: Xuất giao diện WebGIS tương tác] ---")
        cog_path = str(self.config.cog_path.resolve())
        out_html = output_html or self.config.output_webmap_html
        geo_p = geojson_path or self.config.output_geojson

        res_path = export_leaflet_html(
            cog_path=cog_path,
            geojson_data=geo_p if Path(geo_p).exists() else None,
            output_html=out_html,
            titiler_port=self.config.titiler_port,
            titiler_host=self.config.titiler_host,
        )
        return res_path

    def run_all(self, run_odm_if_missing: bool = False) -> Dict[str, Any]:
        """Runs the entire pipeline end-to-end."""
        print("=" * 70)
        print("🛰️ KHỞI CHẠY TOÀN BỘ TIẾN TRÌNH UAV-WEBGIS-AI")
        print("=" * 70)

        # Step 1
        odm_status = self.step1_orthomosaic(run_if_missing=run_odm_if_missing)

        # Step 2
        cog_path = self.step2_convert_cog()

        # Step 3
        server = self.step3_start_server(background=True)

        # Step 4
        geojson_path = self.step4_detect_ai()

        # Step 5
        html_path = self.step5_export_webmap(geojson_path=geojson_path)

        print("\n" + "=" * 70)
        print("🎉 TIẾN TRÌNH HOÀN THÀNH XUẤT SẮC!")
        print(f"👉 Tile Server: {server.base_url}")
        print(f"👉 File GeoJSON: {geojson_path}")
        print(f"👉 Ứng dụng WebMap: {html_path}")
        print("=" * 70)

        return {
            "cog_path": cog_path,
            "tile_url": server.get_tile_url_template(cog_path),
            "geojson_path": geojson_path,
            "webmap_html": html_path,
        }

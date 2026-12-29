"""
CLI interface for UAV-WebGIS-AI using Click.
"""

import sys
from pathlib import Path
from typing import Optional

import click

from .config import PipelineConfig
from .pipeline import UAVPipeline
from .orthomosaic.odm_runner import check_dataset_status, ODMRunner
from .cog.converter import convert_to_cog, validate_cog, inspect_geotiff
from .server.titiler_server import TiTilerServer
from .ai.detector import YOLOSlidingDetector
from .webgis.leaflet_exporter import export_leaflet_html


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """🛰️ UAV-WebGIS-AI: End-to-End UAV Geospatial AI & WebGIS Pipeline CLI."""
    pass


def _parse_classes(classes_str: Optional[str]):
    """Parse a comma-separated list of integer class IDs."""
    if not classes_str:
        return None
    return [int(c.strip()) for c in classes_str.split(",") if c.strip()]


@cli.command("run-all")
@click.option("--dataset", "-d", default="Aerial234", help="Path to UAV dataset directory.")
@click.option("--model", "-m", default="weights/dronevehicle_yolo11x_obb.pt", help="Path or name of YOLO weights.")
@click.option("--port", "-p", default=8000, help="TiTiler server port.")
@click.option("--window-size", "-w", default=1024, help="Sliding window size in pixels.")
@click.option("--stride", "-s", default=800, help="Sliding window stride in pixels.")
@click.option("--imgsz", default=640, type=int, help="Inference input size for YOLO.")
@click.option("--conf", "-c", default=0.25, help="YOLO confidence threshold.")
@click.option("--classes", default=None, help="Comma-separated class IDs (e.g. '3,4,5' for VisDrone vehicles).")
@click.option("--output-geojson", default="detections.geojson", help="Path to output GeoJSON file.")
@click.option("--output-html", default="webmap.html", help="Path to output WebMap HTML file.")
@click.option("--run-odm", is_flag=True, default=False, help="Automatically run ODM if orthophoto is missing.")
def run_all_cmd(dataset, model, port, window_size, stride, imgsz, conf, classes, output_geojson, output_html, run_odm):
    """Chạy toàn bộ pipeline từ đầu đến cuối (ODM -> COG -> TiTiler -> YOLO -> WebGIS)."""
    cfg = PipelineConfig(
        dataset_dir=dataset,
        model_path=model,
        titiler_port=port,
        window_size=window_size,
        stride=stride,
        imgsz=imgsz,
        conf_threshold=conf,
        target_classes=_parse_classes(classes),
        output_geojson=output_geojson,
        output_webmap_html=output_html,
    )
    pipeline = UAVPipeline(config=cfg)
    pipeline.run_all(run_odm_if_missing=run_odm)


@cli.command("odm-check")
@click.argument("dataset_dir", default="Aerial234")
def odm_check_cmd(dataset_dir):
    """Kiểm tra trạng thái bộ dữ liệu ảnh UAV, file GCP và ảnh trực giao."""
    status = check_dataset_status(dataset_dir)
    click.echo(f"📁 Thư mục: {status['dataset_dir']}")
    click.echo(f"📷 Số ảnh UAV: {status['image_count']}")
    click.echo(f"🎯 Điểm GCP: {status['gcp_count']} điểm (Hệ: {status['gcp_crs']})")
    click.echo(f"🗺️ Ảnh trực giao: {status['ortho_exists']} ({status['ortho_size_mb']:.2f} MB)")
    click.echo(f"⚡ File COG: {status['cog_exists']} ({status['cog_size_mb']:.2f} MB)")


@cli.command("cog-convert")
@click.argument("input_tif")
@click.option("--output", "-o", default=None, help="Output COG file path.")
@click.option("--blocksize", "-b", default=256, help="Tile blocksize (e.g. 256, 512).")
@click.option("--compression", default="DEFLATE", help="Compression algorithm (DEFLATE, LZW, etc.).")
@click.option("--force", is_flag=True, default=False, help="Force overwrite existing COG.")
def cog_convert_cmd(input_tif, output, blocksize, compression, force):
    """Chuyển đổi GeoTIFF thông thường sang Cloud Optimized GeoTIFF (COG)."""
    out_cog = convert_to_cog(
        input_tif=input_tif,
        output_cog=output,
        blocksize=blocksize,
        compression=compression,
        overwrite=force,
    )
    val = validate_cog(out_cog)
    click.echo(f"✅ Hoàn thành: {out_cog}")
    click.echo(f"   • Hợp lệ COG: {val['is_valid_cog']}")
    click.echo(f"   • Block Size: {val['block_shape']}")
    click.echo(f"   • Overviews: {val['overview_factors']}")


@cli.command("serve")
@click.option("--host", "-h", default="127.0.0.1", help="Host address.")
@click.option("--port", "-p", default=8000, help="Port to listen on.")
def serve_cmd(host, port):
    """Khởi chạy máy chủ chia lưới bản đồ động TiTiler (Dynamic Tile Server)."""
    server = TiTilerServer(host=host, port=port, log_level="info")
    server.start(background=False)


@cli.command("detect")
@click.argument("raster_path")
@click.option("--model", "-m", default="weights/dronevehicle_yolo11x_obb.pt", help="YOLO model path.")
@click.option("--output", "-o", default="detections.geojson", help="Output GeoJSON path.")
@click.option("--window-size", "-w", default=1024, help="Sliding window size.")
@click.option("--stride", "-s", default=800, help="Sliding window stride.")
@click.option("--imgsz", default=640, type=int, help="Inference input size for YOLO.")
@click.option("--conf", "-c", default=0.25, help="Confidence threshold.")
@click.option("--classes", default=None, help="Comma-separated class IDs (e.g. '3,4,5' for VisDrone vehicles).")
def detect_cmd(raster_path, model, output, window_size, stride, imgsz, conf, classes):
    """Nhận diện đối tượng trên GeoTIFF bằng YOLO sliding window và xuất GeoJSON."""
    detector = YOLOSlidingDetector(model_path=model, conf_thresh=conf)
    features, summary = detector.detect(
        raster_path=raster_path,
        window_size=window_size,
        stride=stride,
        target_classes=_parse_classes(classes),
        output_geojson=output,
        imgsz=imgsz,
    )
    click.echo(f"🎯 Đã phát hiện {len(features)} đối tượng. Lưu tại: {output}")


@cli.command("webmap")
@click.argument("cog_path")
@click.option("--geojson", "-g", default="detections.geojson", help="Path to detections GeoJSON.")
@click.option("--output", "-o", default="webmap.html", help="Path to output HTML file.")
@click.option("--port", "-p", default=8000, help="TiTiler server port.")
def webmap_cmd(cog_path, geojson, output, port):
    """Xuất giao diện WebMap tương tác Leaflet JS độc lập."""
    out_html = export_leaflet_html(
        cog_path=cog_path,
        geojson_data=geojson if Path(geojson).exists() else None,
        output_html=output,
        titiler_port=port,
    )
    click.echo(f"🌐 Đã xuất WebMap ra file: {out_html}")


if __name__ == "__main__":
    cli()

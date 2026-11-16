"""
COG Converter: Converts standard GeoTIFF files to Cloud Optimized GeoTIFF (COG)
and verifies internal tile block sizes and pyramid overviews.
"""

import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional

import rasterio


def inspect_geotiff(tif_path: str) -> Dict[str, Any]:
    """
    Reads metadata, coordinate reference system (CRS), GeoTransform,
    bounds, dimensions, and band count of a GeoTIFF.
    """
    path = Path(tif_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {tif_path}")

    with rasterio.open(path) as src:
        info = {
            "path": str(path.resolve()),
            "driver": src.driver,
            "width": src.width,
            "height": src.height,
            "count": src.count,
            "crs": str(src.crs),
            "transform": list(src.transform),
            "bounds": {
                "left": src.bounds.left,
                "bottom": src.bounds.bottom,
                "right": src.bounds.right,
                "top": src.bounds.top,
            },
            "dtypes": src.dtypes,
            "nodata": src.nodata,
            "block_shapes": src.block_shapes,
            "is_tiled": src.is_tiled,
            "overviews": [src.overviews(i) for i in src.indexes],
            "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        }
    return info


def validate_cog(cog_path: str) -> Dict[str, Any]:
    """
    Validates whether a GeoTIFF satisfies COG specifications
    (internal tiling 256x256 or 512x512, overview pyramid levels).
    """
    info = inspect_geotiff(cog_path)

    is_tiled = info.get("is_tiled", False)
    block_shape = info["block_shapes"][0] if info["block_shapes"] else (0, 0)
    has_overviews = any(len(ov) > 0 for ov in info.get("overviews", []))

    # A valid COG is tiled and usually has overview decimation factors (unless very small)
    is_cog = is_tiled and (block_shape[0] in [256, 512] and block_shape[1] in [256, 512])

    return {
        "is_valid_cog": is_cog,
        "is_tiled": is_tiled,
        "block_shape": block_shape,
        "has_overviews": has_overviews,
        "overview_factors": info["overviews"][0] if info["overviews"] else [],
        "driver": info["driver"],
        "crs": info["crs"],
        "size_mb": info["size_mb"],
    }


def convert_to_cog(
    input_tif: str,
    output_cog: Optional[str] = None,
    blocksize: int = 256,
    compression: str = "DEFLATE",
    use_docker_odm: bool = False,
    docker_image: str = "opendronemap/odm:latest",
    overwrite: bool = False,
) -> str:
    """
    Converts a standard GeoTIFF to Cloud Optimized GeoTIFF (COG).
    Tries rio-cogeo -> local gdal_translate -> Docker ODM gdal_translate.
    """
    input_path = Path(input_tif).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_tif}")

    if output_cog is None:
        output_cog = str(input_path.parent / f"{input_path.stem}_cog.tif")

    output_path = Path(output_cog).resolve()

    if output_path.exists() and not overwrite:
        print(f"ℹ️ File COG đã tồn tại: {output_path}")
        return str(output_path)

    # Method 1: Try rio_cogeo if available (Pure Python/C library)
    try:
        from rio_cogeo.cogeo import cog_translate
        from rio_cogeo.profiles import cog_profiles

        print(f"🔄 Chuyển đổi sang COG bằng rio-cogeo...")
        dst_profile = cog_profiles.get(compression.lower())
        dst_profile.update(dict(blockxsize=blocksize, blockysize=blocksize))

        cog_translate(
            input_path,
            output_path,
            dst_profile,
            in_memory=False,
            quiet=False,
        )
        print(f"✅ Tạo COG thành công: {output_path}")
        return str(output_path)
    except Exception as e:
        print(f"⚠️ rio-cogeo không khả dụng hoặc gặp lỗi ({e}), chuyển sang phương thức dự phòng...")

    # Method 2: Try local gdal_translate if installed on host
    if shutil.which("gdal_translate") and not use_docker_odm:
        print("🔄 Chuyển đổi sang COG bằng gdal_translate cục bộ...")
        cmd = [
            "gdal_translate",
            str(input_path),
            str(output_path),
            "-of", "COG",
            "-co", f"COMPRESS={compression}",
            "-co", f"BLOCKSIZE={blocksize}",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            print(f"✅ Tạo COG thành công: {output_path}")
            return str(output_path)
        else:
            print(f"⚠️ Lỗi gdal_translate cục bộ: {res.stderr}")

    # Method 3: Use GDAL inside Docker ODM container
    print("🔄 Chuyển đổi sang COG bằng Docker OpenDroneMap...")
    parent_dir = input_path.parent
    rel_input = input_path.name
    rel_output = output_path.name

    docker_cmd = [
        "docker", "run", "--rm",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{parent_dir}:/data",
        "--entrypoint", "/code/SuperBuild/install/bin/gdal_translate",
        docker_image,
        f"/data/{rel_input}",
        f"/data/{rel_output}",
        "-of", "COG",
        "-co", f"COMPRESS={compression}",
    ]
    res = subprocess.run(docker_cmd, capture_output=True, text=True)
    if res.returncode == 0:
        print(f"✅ Tạo COG thành công: {output_path}")
        return str(output_path)
    else:
        raise RuntimeError(f"Chuyển đổi COG thất bại: {res.stderr}")

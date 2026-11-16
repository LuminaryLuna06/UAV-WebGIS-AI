"""
ODM Runner: Manages OpenDroneMap (ODM CLI / Docker) orthomosaic generation.
"""

import os
import glob
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional


def check_dataset_status(dataset_dir: str) -> Dict[str, Any]:
    """
    Inspects a dataset directory for raw UAV images, GCP ground control points,
    and existing orthomosaic outputs.
    """
    dataset_path = Path(dataset_dir)
    status: Dict[str, Any] = {
        "dataset_dir": str(dataset_path.resolve()),
        "has_images": False,
        "image_count": 0,
        "has_gcp": False,
        "gcp_count": 0,
        "gcp_crs": None,
        "ortho_exists": False,
        "ortho_path": None,
        "ortho_size_mb": 0.0,
        "cog_exists": False,
        "cog_path": None,
        "cog_size_mb": 0.0,
    }

    if not dataset_path.exists():
        return status

    # Check images (either in dataset_dir/images/ or directly in dataset_dir/)
    img_patterns = ["*.jpg", "*.jpeg", "*.tif", "*.tiff", "*.JPG", "*.JPEG", "*.TIF", "*.TIFF"]
    images = []
    images_dir = dataset_path / "images"
    target_dir = images_dir if images_dir.is_dir() else dataset_path

    for pat in img_patterns:
        images.extend(glob.glob(str(target_dir / pat)))

    status["has_images"] = len(images) > 0
    status["image_count"] = len(images)

    # Check GCP file
    gcp_file = dataset_path / "gcp_list.txt"
    if gcp_file.exists():
        status["has_gcp"] = True
        try:
            with open(gcp_file, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]
            if lines:
                status["gcp_crs"] = lines[0]
                status["gcp_count"] = max(0, len(lines) - 1)
        except Exception as e:
            status["gcp_error"] = str(e)

    # Check Orthophoto
    ortho_file = dataset_path / "odm_orthophoto" / "odm_orthophoto.tif"
    if ortho_file.exists():
        status["ortho_exists"] = True
        status["ortho_path"] = str(ortho_file.resolve())
        status["ortho_size_mb"] = ortho_file.stat().st_size / (1024 * 1024)

    # Check COG
    cog_file = dataset_path / "odm_orthophoto" / "odm_orthophoto_cog.tif"
    if cog_file.exists():
        status["cog_exists"] = True
        status["cog_path"] = str(cog_file.resolve())
        status["cog_size_mb"] = cog_file.stat().st_size / (1024 * 1024)

    return status


class ODMRunner:
    """Orchestrates OpenDroneMap execution via Docker or Native CLI."""

    def __init__(
        self,
        docker_image: str = "opendronemap/odm:latest",
        use_docker: bool = True,
    ):
        self.docker_image = docker_image
        self.use_docker = use_docker

    def build_command(
        self,
        dataset_dir: str,
        end_with: str = "odm_orthophoto",
        cog: bool = True,
        dsm: bool = True,
        extra_args: Optional[List[str]] = None,
    ) -> List[str]:
        """Constructs the command to execute ODM."""
        abs_dataset = str(Path(dataset_dir).resolve())

        if self.use_docker:
            uid = os.getuid()
            gid = os.getgid()
            cmd = [
                "docker", "run", "--rm",
                "--user", f"{uid}:{gid}",
                "-w", "/tmp",
                "-v", f"{abs_dataset}:/datasets/project",
                self.docker_image,
                "--project-path", "/datasets",
                "project",
                "--end-with", end_with,
            ]
        else:
            cmd = ["odm", abs_dataset, "--end-with", end_with]

        if cog:
            cmd.append("--cog")
        if dsm:
            cmd.append("--dsm")

        if extra_args:
            cmd.extend(extra_args)

        return cmd

    def run(
        self,
        dataset_dir: str,
        end_with: str = "odm_orthophoto",
        cog: bool = True,
        dsm: bool = True,
        extra_args: Optional[List[str]] = None,
        stream_output: bool = True,
    ) -> int:
        """Executes the ODM command and streams/logs output."""
        cmd = self.build_command(
            dataset_dir=dataset_dir,
            end_with=end_with,
            cog=cog,
            dsm=dsm,
            extra_args=extra_args,
        )

        print(f"🚀 Khởi chạy OpenDroneMap: {' '.join(cmd)}")

        if stream_output:
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if process.stdout:
                for line in process.stdout:
                    print(line, end="")
            process.wait()
            return process.returncode
        else:
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                print(f"Lỗi ODM: {res.stderr}")
            return res.returncode

#!/usr/bin/env python3
"""
Entrypoint for UAV-WebGIS-AI project.
Run:
    python main.py run-all --dataset Aerial234
    python main.py odm-check Aerial234
    python main.py serve --port 8000
    python main.py detect <path_to_cog.tif>
    python main.py webmap <path_to_cog.tif>
"""

import sys
from pathlib import Path

# Ensure src is on python path
sys.path.insert(0, str(Path(__file__).parent.resolve()))

from src.cli import cli

if __name__ == "__main__":
    cli()

# 🛰️ UAV-WebGIS-AI

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-TiTiler-009688.svg)](https://developmentseed.org/titiler/)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-00ffff.svg)](https://github.com/ultralytics/ultralytics)
[![GDAL COG](https://img.shields.io/badge/GDAL-Cloud_Optimized_GeoTIFF-green.svg)](https://cogeo.org/)
[![Leaflet JS](https://img.shields.io/badge/WebGIS-Leaflet_1.9.4-brightgreen.svg)](https://leafletjs.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Industrial Geospatial AI & WebGIS Pipeline**: Tích hợp toàn diện từ trắc địa ảnh UAV, ghép ảnh trực giao (WebODM), tối ưu hóa Cloud Optimized GeoTIFF (COG), máy chủ chia lưới bản đồ động (TiTiler), nhận diện thị giác máy tính (YOLOv8 sliding window), không gian hóa tọa độ (WGS84 EPSG:4326), đến trực quan hóa bản đồ số tương tác (Leaflet JS & Folium).

---

## 📑 Mục lục
1. [Kiến trúc hệ thống](#-kiến-trúc-hệ-thống)
2. [Tính năng nổi bật](#-tính-năng-nổi-bật)
3. [Cấu trúc mã nguồn module hóa](#-cấu-trúc-mã-nguồn-module-hóa)
4. [Cài đặt](#-cài-đặt)
5. [Hướng dẫn sử dụng](#-hướng-dẫn-sử-dụng)
   - [Sử dụng Command Line Interface (CLI)](#1-sử-dụng-command-line-interface-cli)
   - [Sử dụng Python Modular API](#2-sử-dụng-python-modular-api)
   - [Chạy qua Jupyter Notebook](#3-chạy-qua-jupyter-notebook)
6. [Chi tiết 5 giai đoạn cốt lõi](#-chi-tiết-5-giai-đoạn-cốt-lõi)
7. [Kết quả mẫu & Demo](#-kết-quả-mẫu--demo)
8. [Tác giả & Bản quyền](#-tác-giả--bản-quyền)

---

## 🏛️ Kiến trúc hệ thống

```mermaid
flowchart TD
    subgraph S0["0. Dữ liệu đầu vào"]
        A1["Tập ảnh UAV (.JPG/.TIF) có thẻ GPS EXIF"]
        A2["File điểm khống chế mặt đất gcp_list.txt (Tùy chọn)"]
    end

    subgraph S1["1. Ghép ảnh trực giao (WebODM / ODM CLI)"]
        B1["SfM: Nhận diện điểm tương đồng & Khai thác GPS"]
        B2["Bundle Adjustment (Cân chỉnh hình học với GCP)"]
        B3["Xuất ảnh trực giao odm_orthophoto.tif (GeoTIFF)"]
        B1 --> B2 --> B3
    end

    subgraph S2["2. Chuẩn hóa COG & Metadata (GDAL / rio-cogeo)"]
        C1["Đọc CRS, GeoTransform, Bounds"]
        C2["Chuyển đổi sang Cloud Optimized GeoTIFF (COG)"]
        C3["Khởi tạo Tiling nội bộ 256x256 / 512x512 & Kim tự tháp Overviews"]
        C4[("odm_orthophoto_cog.tif")]
        C1 --> C2 --> C3 --> C4
    end

    subgraph S3["3. Máy chủ bản đồ động (TiTiler Dynamic Tile Server)"]
        D1["Khởi chạy Uvicorn / TiTiler (Background Daemon Thread)"]
        D2["Nhận HTTP Range Request từ Webmap"]
        D3["Render XYZ Tile trực tiếp theo thời gian thực từ COG"]
        D4["Endpoint: /cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png"]
        D1 --> D2 --> D3 --> D4
    end

    subgraph S4["4. AI & Không gian hóa (YOLOv8 + Pyproj)"]
        E1["Cắt ô trượt Sliding Window (640x640, stride 500)"]
        E2["Inference nhận diện vật thể bằng YOLOv8"]
        E3["NMS khử trùng lặp bounding box giữa các ô trượt"]
        E4["Biến đổi Affine: Pixel cục bộ -> Pixel toàn ảnh -> UTM"]
        E5["Chuyển đổi hệ tọa độ: UTM -> WGS84 Lat/Lon (EPSG:4326)"]
        E6[("detections.geojson")]
        E1 --> E2 --> E3 --> E4 --> E5 --> E6
    end

    subgraph S5["5. Trực quan hóa WebGIS (Leaflet JS / Folium)"]
        F1["Lớp nền Base: OpenStreetMap (OSM)"]
        F2["Lớp Raster: Ảnh trực giao UAV từ TiTiler XYZ"]
        F3["Lớp Vector: Bounding Boxes từ detections.geojson"]
        F4["Webmap tương tác: Zoom sâu, Popup thông tin, Layer Control"]
        F1 --> F4
        F2 --> F4
        F3 --> F4
    end

    A1 --> B1
    A2 --> B2
    B3 --> C1
    C4 --> D2
    C4 --> E1
    D4 --> F2
    E6 --> F3
```

---

## ✨ Tính năng nổi bật

- 🚁 **Hỗ trợ tự động hóa WebODM / ODM CLI**: Kiểm tra và gọi trực tiếp OpenDroneMap engine qua Docker để ghép ảnh trực giao và xử lý GCP độ chính xác centimet.
- ⚡ **Chuẩn hóa Cloud Optimized GeoTIFF (COG)**: Tự động tạo khối tile 256x256/512x512 và các tầng kim tự tháp (overviews đa tỷ lệ), hỗ trợ đọc trực tiếp qua HTTP Range Request mà không cần tải toàn bộ ảnh gigabyte về RAM.
- 🗺️ **TiTiler Dynamic Tile Server**: Máy chủ chia lưới tile động chuẩn XYZ/WebMercatorQuad dựa trên FastAPI, hỗ trợ đa luồng (daemon thread) không làm nghẽn tiến trình chính.
- 🧠 **YOLOv8 Sliding Window Tiling Inference**: Kỹ thuật trượt cửa sổ giữ nguyên 100% độ phân giải ban đầu của ảnh UAV siêu lớn, không làm co ảnh hay mất đối tượng nhỏ (người, xe hơi, tàu thuyền, công trình...).
- 🌐 **Spatial Georeferencing chuẩn quốc tế**: Chuyển đổi chính xác từ tọa độ pixel sang UTM và hệ tọa độ trắc địa toàn cầu WGS84 (EPSG:4326), xuất ra file chuẩn GeoJSON FeatureCollection.
- 📍 **Lọc trùng lặp không gian (Spatial NMS)**: Loại bỏ các bounding box bị nhận diện lặp lại tại vùng giao nhau giữa các cửa sổ trượt.
- 📱 **Giao diện WebGIS tương tác đa tầng**: Cung cấp cả giao diện Folium (cho Jupyter) và ứng dụng Leaflet JS HTML5 độc lập với bộ điều khiển Layer Control, hiệu ứng Popup thông tin và thống kê thời gian thực.

---

## 📂 Cấu trúc mã nguồn module hóa

```text
UAV-WebGIS-AI/
├── .gitignore                      # Cấu hình bỏ qua file nặng (.tif, raw images, .venv)
├── LICENSE                         # Giấy phép mã nguồn mở MIT
├── README.md                       # Tài liệu hướng dẫn dự án chi tiết
├── requirements.txt                # Danh sách thư viện phụ thuộc
├── pyproject.toml                  # Cấu hình gói và CLI entrypoint
├── main.py                         # Điểm khởi chạy CLI chính
├── notebooks/
│   └── TH_WebODM_TiTiler_YOLO_WebMap.ipynb  # Notebook thực hành chi tiết từng bước
├── docs/
│   ├── architecture.md             # Báo cáo kiến trúc và phân tích chuyên sâu
│   └── project_knowledge_summary.md # Cẩm nang tổng hợp kiến thức & từ khóa phục vụ báo cáo
├── sample_outputs/
│   ├── detections.geojson          # Kết quả GeoJSON mẫu đã phát hiện
│   └── webmap.html                 # Bản đồ Webmap Leaflet JS demo
├── tests/
│   ├── __init__.py
│   └── test_pipeline.py            # Unit test kiểm tra logic biến đổi tọa độ, NMS, COG
└── src/
    ├── __init__.py                 # Thông tin package version
    ├── config.py                   # Cấu hình tham số hệ thống tập trung
    ├── pipeline.py                 # Lớp UAVPipeline điều phối toàn bộ luồng
    ├── cli.py                      # Bộ lệnh CLI (Click)
    ├── orthomosaic/                # Giai đoạn 1: ODM Runner & Kiểm tra dữ liệu
    │   ├── __init__.py
    │   └── odm_runner.py           # Gọi Docker ODM, kiểm tra ảnh UAV & file GCP
    ├── cog/                        # Giai đoạn 2: Tối ưu COG
    │   ├── __init__.py
    │   └── converter.py            # Chuyển đổi GeoTIFF sang COG & xác thực pyramids
    ├── server/                     # Giai đoạn 3: Dynamic Tile Server
    │   ├── __init__.py
    │   └── titiler_server.py       # Quản lý FastAPI/TiTiler qua Uvicorn daemon
    ├── ai/                         # Giai đoạn 4: YOLO & Georeferencing
    │   ├── __init__.py
    │   ├── detector.py             # Sliding window inference & NMS deduplication
    │   └── georeferencing.py       # Biến đổi Affine Pixel -> UTM -> WGS84 GeoJSON
    └── webgis/                     # Giai đoạn 5: WebGIS & Trực quan hóa
        ├── __init__.py
        ├── folium_map.py           # Khởi tạo bản đồ Folium cho Notebook
        └── leaflet_exporter.py     # Xuất ứng dụng Leaflet JS độc lập
```

---

## 🚀 Cài đặt

### 1. Yêu cầu hệ thống
- Hệ điều hành: Linux / macOS / Windows (WSL2)
- Python: `>= 3.9`
- Docker (Tùy chọn: Dùng khi cần dựng ảnh trực giao từ ảnh thô bằng OpenDroneMap)

### 2. Cài đặt môi trường Python
```bash
# Clone repository
git clone https://github.com/LuminaryLuna06/UAV-WebGIS-AI.git
cd UAV-WebGIS-AI

# Khởi tạo và kích hoạt môi trường ảo
python3 -m venv .venv
source .venv/bin/activate  # Trên Windows: .venv\Scripts\activate

# Cài đặt các thư viện cần thiết
pip install -r requirements.txt

# Hoặc cài đặt package ở chế độ development
pip install -e .
```

---

## 💻 Hướng dẫn sử dụng

### 1. Sử dụng Command Line Interface (CLI)

Bộ công cụ cung cấp lệnh `uav-pipeline` (hoặc `python main.py`):

```bash
# Xem hướng dẫn các lệnh
python main.py --help

# 1. Kiểm tra bộ dữ liệu ảnh drone và GCP
python main.py odm-check path/to/dataset_dir

# 2. Chuyển đổi GeoTIFF thông thường sang COG
python main.py cog-convert path/to/odm_orthophoto.tif -o path/to/odm_orthophoto_cog.tif

# 3. Khởi chạy độc lập Dynamic Tile Server TiTiler (cổng 8000)
python main.py serve --port 8000

# 4. Nhận diện đối tượng bằng YOLO sliding window và xuất GeoJSON
python main.py detect path/to/odm_orthophoto_cog.tif --model yolov8n.pt -o detections.geojson

# 5. Xuất ứng dụng Webmap HTML độc lập
python main.py webmap path/to/odm_orthophoto_cog.tif --geojson detections.geojson -o webmap.html

# 6. Chạy TOÀN BỘ pipeline từ đầu đến cuối chỉ với 1 lệnh
python main.py run-all --dataset Aerial234 --model yolov8n.pt --port 8000
```

---

### 2. Sử dụng Python Modular API

Bạn có thể dễ dàng nhúng các module vào dự án Python khác hoặc backend FastAPI:

```python
from src.config import PipelineConfig
from src.pipeline import UAVPipeline

# Khởi tạo cấu hình
cfg = PipelineConfig(
    dataset_dir="Aerial234",
    model_path="yolov8n.pt",
    window_size=640,
    stride=500,
    conf_threshold=0.25,
    titiler_port=8000
)

# Khởi chạy Pipeline
pipeline = UAVPipeline(config=cfg)

# 1. Chuẩn hóa sang COG
cog_path = pipeline.step2_convert_cog()

# 2. Bật Tile Server ngầm
server = pipeline.step3_start_server(background=True)

# 3. Nhận diện AI và xuất GeoJSON
geojson_path = pipeline.step4_detect_ai()

# 4. Xuất WebMap HTML
html_path = pipeline.step5_export_webmap()
print(f"Bản đồ đã sẵn sàng tại: {html_path}")
```

Hoặc gọi trực tiếp từng module độc lập:

```python
from src.ai import YOLOSlidingDetector
from src.cog import validate_cog
from src.webgis import export_leaflet_html

# Kiểm tra file COG
val = validate_cog("path/to/ortho_cog.tif")
print("Cấu trúc kim tự tháp:", val["overview_factors"])

# Chạy detector
detector = YOLOSlidingDetector(model_path="yolov8n.pt", conf_thresh=0.3)
features, summary = detector.detect("path/to/ortho_cog.tif", output_geojson="output.geojson")

# Xuất Webmap
export_leaflet_html(
    cog_path="path/to/ortho_cog.tif",
    geojson_data="output.geojson",
    output_html="my_webmap.html"
)
```

---

### 3. Chạy qua Jupyter Notebook

Nếu bạn muốn học tập trực quan và quan sát từng bước xử lý dữ liệu viễn thám:
```bash
jupyter notebook notebooks/TH_WebODM_TiTiler_YOLO_WebMap.ipynb
```
Notebook chứa đầy đủ giải thích lý thuyết trắc địa, công thức toán học ma trận Affine, hình ảnh trực quan và bản đồ Folium nhúng trực tiếp.

---

## 🔬 Chi tiết 5 giai đoạn cốt lõi

| Giai đoạn | Công nghệ chính | Đầu vào (Input) | Đầu ra (Output) | Vai trò trắc địa & Trí tuệ nhân tạo |
| :--- | :--- | :--- | :--- | :--- |
| **1. Ghép ảnh trắc địa** | OpenDroneMap (ODM CLI) | Ảnh UAV con + GPS EXIF + File GCP | `odm_orthophoto.tif` & `dsm.tif` | Tái tạo SfM 3D và nắn chỉnh trực giao bình sai toàn cục. |
| **2. Tối ưu COG** | GDAL / rio-cogeo | GeoTIFF thông thường | `odm_orthophoto_cog.tif` | Cấu trúc lát gạch $256\times 256$ và Overviews đa tỷ lệ. |
| **3. Máy chủ bản đồ** | TiTiler (FastAPI) | File COG trên đĩa / S3 | Dynamic XYZ Tiles (`/z/x/y.png`) | Cắt và render tile ảnh trực tiếp theo thời gian thực qua HTTP Range Request. |
| **4. AI & Không gian hóa**| YOLOv8 + Pyproj | Cửa sổ trượt $640\times 640$ | `detections.geojson` (WGS84) | Nhận diện đối tượng và chiếu tọa độ pixel sang tọa độ kinh/vĩ độ quốc tế. |
| **5. Giao diện WebGIS** | Leaflet JS / Folium | OSM + TiTiler Tiles + GeoJSON | Webmap tương tác đa lớp | Trực quan hóa bản đồ số, bật tắt layer, phóng to thu nhỏ mượt mà. |

---

## 🗺️ Kết quả mẫu & Demo

Thư mục [`sample_outputs/`](sample_outputs/) cung cấp sẵn kết quả demo thực tế chạy trên bộ dữ liệu UAV khuôn viên đại học (Aerial234 - 235 ảnh drone):
- [`sample_outputs/detections.geojson`](sample_outputs/detections.geojson): Chứa tọa độ địa lý WGS84 chuẩn của toàn bộ xe hơi và vật thể được phát hiện.
- [`sample_outputs/webmap.html`](sample_outputs/webmap.html): Ứng dụng WebMap hoàn chỉnh. Bạn có thể mở trực tiếp file này trên bất kỳ trình duyệt web nào (Chrome, Firefox, Safari, Edge) để trải nghiệm giao diện.

---

## 🧪 Kiểm thử (Unit Tests)

Dự án đi kèm bộ unit test hoàn chỉnh kiểm tra logic biến đổi Affine, phép chiếu Pyproj, cấu trúc GeoJSON và thuật toán NMS:
```bash
python -m unittest discover -s tests
```

---

## 📄 Giấy phép (License)
Dự án được phát hành theo giấy phép [MIT License](LICENSE). Tự do sử dụng cho mục đích học tập, nghiên cứu và thương mại.

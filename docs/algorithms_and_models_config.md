# Cấu Hình Thuật Toán, Mô Hình & Tham Số Đầu Vào / Đầu Ra

Tài liệu tham chiếu kỹ thuật tập trung cho toàn bộ các thuật toán, mô hình AI, tham số cấu hình mặc định, cờ dòng lệnh (CLI), dữ liệu đầu vào (`Input`) và đầu ra (`Output`) của pipeline **UAV-WebGIS-AI**.

Mọi giá trị mặc định trong tài liệu này khớp trực tiếp với mã nguồn trong thư mục [`src/`](../src/).

---

## 1. Cấu hình trung tâm (`PipelineConfig`)

Định nghĩa tại [`src/config.py`](../src/config.py) và ánh xạ sang CLI tại [`src/cli.py`](../src/cli.py).

| Nhóm | Tham số (`PipelineConfig`) | Kiểu dữ liệu | Mặc định | Cờ CLI tương ứng | Mô tả |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Đường dẫn** | `dataset_dir` | `str` | `"Aerial234"` | `-d, --dataset` (`run-all`) | Thư mục gốc bộ dữ liệu UAV |
| | `ortho_rel_path` | `str` | `"odm_orthophoto/odm_orthophoto.tif"` | — | Đường dẫn tương đối tới ảnh trực giao GeoTIFF |
| | `cog_rel_path` | `str` | `"odm_orthophoto/odm_orthophoto_cog.tif"` | — | Đường dẫn tương đối tới ảnh COG sau tối ưu |
| | `gcp_filename` | `str` | `"gcp_list.txt"` | — | Tên file điểm khống chế mặt đất (GCP) |
| | `output_geojson` | `str` | `"detections.geojson"` | `--output-geojson` (`run-all`), `-o` (`detect`) | File GeoJSON lưu kết quả phát hiện AI |
| | `output_webmap_html` | `str` | `"webmap.html"` | `--output-html` (`run-all`), `-o` (`webmap`) | File HTML bản đồ WebGIS Leaflet độc lập |
| **ODM / Docker** | `docker_odm_image` | `str` | `"opendronemap/odm:latest"` | — | Docker image OpenDroneMap (môi trường hiện tại: `3.6.2`, `linux/arm64`) |
| | `odm_end_with` | `str` | `"odm_orthophoto"` | — | Giai đoạn dừng của ODM (`odm_orthophoto` bỏ qua tạo `odm_report`) |
| | `odm_enable_cog` | `bool` | `True` | — | Thêm cờ `--cog` khi chạy ODM |
| | `odm_enable_dsm` | `bool` | `True` | — | Thêm cờ `--dsm` để xuất mô hình bề mặt số |
| **TiTiler** | `titiler_host` | `str` | `"127.0.0.1"` | `-h, --host` (`serve`) | Địa chỉ lắng nghe của máy chủ tile động |
| | `titiler_port` | `int` | `8000` | `-p, --port` (`run-all`, `serve`, `webmap`) | Cổng HTTP của TiTiler |
| | `titiler_log_level` | `str` | `"warning"` | *(cứng `"info"` ở `serve`)* | Mức log của Uvicorn |
| **YOLO AI** | `model_path` | `str` | `"weights/dronevehicle_yolo11x_obb.pt"` | `-m, --model` (`run-all`, `detect`) | Đường dẫn file trọng số `.pt` |
| | `window_size` | `int` | `1024` | `-w, --window-size` (`run-all`, `detect`) | Kích thước cửa sổ trượt (pixel) |
| | `stride` | `int` | `800` | `-s, --stride` (`run-all`, `detect`) | Bước trượt (pixel); độ chồng lấn ≈ **21.9%** |
| | `imgsz` | `Optional[int]` | `640` | `--imgsz` (`run-all`, `detect`) | Kích thước ảnh đưa vào suy luận YOLO |
| | `conf_threshold` | `float` | `0.25` | `-c, --conf` (`run-all`, `detect`) | Ngưỡng độ tin cậy tối thiểu |
| | `iou_threshold` | `float` | `0.45` | — | Ngưỡng IoU cho NMS nội bộ tile và NMS toàn cục |
| | `target_classes` | `Optional[List[int]]` | `None` | `--classes` (`run-all`, `detect`) | Danh sách ID lớp cần lọc (vd: `'3,4,5'`); `None` = lấy mọi lớp |
| **COG** | `cog_blocksize` | `int` | `256` | `-b, --blocksize` (`cog-convert`) | Kích thước khối tile nội bộ (256 hoặc 512) |
| | `cog_compression` | `str` | `"DEFLATE"` | `--compression` (`cog-convert`) | Thuật toán nén GeoTIFF (`DEFLATE`, `LZW`, ...) |

---

## 2. Giai đoạn 1: Trắc địa ảnh UAV — OpenDroneMap (ODM)

Triển khai tại [`src/orthomosaic/odm_runner.py`](../src/orthomosaic/odm_runner.py) và [`scripts/odm.sh`](../scripts/odm.sh).

### Thuật toán sử dụng
- **OpenSfM:** Trích xuất đặc trưng (Feature Extraction), khớp đặc trưng giữa các ảnh chồng phủ (Feature Matching), gộp chuỗi điểm liên kết (Track Merging), và tái tạo 3D Structure from Motion (SfM).
- **Bundle Adjustment (BA):** Tối ưu đồng thời tham số nội/ngoại camera và đám mây điểm 3D dựa trên GPS EXIF (mặc định) hoặc neo chặt theo tọa độ thực địa `gcp_list.txt` (triệt tiêu độ trôi tỷ lệ và sai lệch mốc cao độ `Z`).
- **MVS Texturing & Orthophoto Generation:** Dựng lưới bề mặt 3D, phủ texture và nắn chỉnh trực giao ra ảnh GeoTIFF phẳng theo hệ UTM.

### Tham số đầu vào

| Hàm / Lớp | Tham số | Kiểu | Mặc định | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| `ODMRunner.__init__` | `docker_image` | `str` | `"opendronemap/odm:latest"` | Image ODM chạy qua Docker |
| | `use_docker` | `bool` | `True` | `False` = gọi CLI `odm` cục bộ |
| `ODMRunner.run` / `build_command` | `dataset_dir` | `str` | *(bắt buộc)* | Mount vào `/datasets/project` |
| | `end_with` | `str` | `"odm_orthophoto"` | Bước kết thúc pipeline ODM |
| | `cog` | `bool` | `True` | Truyền cờ `--cog` |
| | `dsm` | `bool` | `True` | Truyền cờ `--dsm` |
| | `extra_args` | `Optional[List[str]]` | `None` | Các cờ ODM bổ sung |
| | `stream_output` | `bool` | `True` | In trực tiếp log stdout/stderr |

**Các cờ ODM CLI quan trọng khi chạy qua `scripts/odm.sh`:**
- `--gcp /datasets/project/gcp_list.txt`: Đường dẫn file GCP bên trong container *(mặc định ODM 3.6.2 là `None`, do đó cần truyền tường minh qua `scripts/odm.sh` hoặc `extra_args` vì `ODMRunner.build_command()` hiện chưa tự chèn cờ này)*.
- `--fast-orthophoto`: Dựng nhanh trực giao (bỏ qua dense point cloud nặng).
- `--orthophoto-resolution <cm/px>`: Độ phân giải mặt đất GSD (vd: `5` = `5.0 cm/px`).
- `--max-concurrency <N>`: Số luồng CPU tối đa (vd: `4` trên máy ảo Colima 8 GB RAM).

### Input & Output
- **Input:**
  - Thư mục ảnh UAV `<dataset_dir>/images/` (`.jpg`, `.jpeg`, `.tif`, `.tiff`) có thẻ GPS EXIF. *(Nếu ảnh nằm trực tiếp trong `<dataset_dir>/`, `scripts/odm.sh` tự tạo thư mục `images/` và hardlink vào).*
  - *(Tùy chọn)* `<dataset_dir>/gcp_list.txt` theo chuẩn ODM:
    ```text
    EPSG:<code> hoặc <+proj=utm +zone=... +ellps=WGS84 +datum=WGS84 +units=m +no_defs>
    <geo_x> <geo_y> <geo_z> <im_x> <im_y> <image_name> [gcp_name]
    ```
- **Output:**
  - `odm_orthophoto/odm_orthophoto.tif` (GeoTIFF RGBA `uint8`, CRS UTM).
  - `odm_dem/dsm.tif` (khi bật `--dsm` và không dừng sớm trước bước DEM).
  - `opensfm/stats/stats.json` (thống kê tái tạo 3D, reprojection error, GPS/GCP RMSE, CE90, LE90).
  - `ODMRunner.run()` trả về mã thoát `int` (`0` = thành công).
  - `check_dataset_status(dataset_dir)` trả về `dict`: `dataset_dir`, `has_images`, `image_count`, `has_gcp`, `gcp_count`, `gcp_crs`, `ortho_exists`, `ortho_path`, `ortho_size_mb`, `cog_exists`, `cog_path`, `cog_size_mb`.

---

## 3. Giai đoạn 2: Chuyển đổi & Xác thực Cloud Optimized GeoTIFF (COG)

Triển khai tại [`src/cog/converter.py`](../src/cog/converter.py).

### Thuật toán chuyển đổi 3 tầng dự phòng
1. **Ưu tiên 1 (`rio-cogeo`):** `rio_cogeo.cogeo.cog_translate` (tự tạo khối tile và tháp overviews trực tiếp trong Python, không cần Docker).
2. **Ưu tiên 2 (GDAL cục bộ):** `gdal_translate <in> <out> -of COG -co COMPRESS=<compression> -co BLOCKSIZE=<blocksize>`.
3. **Ưu tiên 3 (Docker ODM):** Gọi `/code/SuperBuild/install/bin/gdal_translate` bên trong container `opendronemap/odm:latest`.

### Tham số đầu vào

| Hàm | Tham số | Kiểu | Mặc định | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| `convert_to_cog` | `input_tif` | `str` | *(bắt buộc)* | File GeoTIFF đầu vào |
| | `output_cog` | `Optional[str]` | `None` | Mặc định: `<stem>_cog.tif` cùng thư mục |
| | `blocksize` | `int` | `256` | Kích thước khối tile nội bộ (`256` hoặc `512`) |
| | `compression` | `str` | `"DEFLATE"` | Lấy profile từ `cog_profiles.get(compression.lower())` |
| | `use_docker_odm` | `bool` | `False` | Bỏ qua `gdal_translate` cục bộ để dùng Docker |
| | `docker_image` | `str` | `"opendronemap/odm:latest"` | Image dự phòng ở tầng 3 |
| | `overwrite` | `bool` | `False` | Ghi đè nếu file COG đích đã tồn tại |
| `validate_cog` | `cog_path` | `str` | *(bắt buộc)* | Kiểm tra `is_tiled` và `block_shape ∈ {256, 512}` |
| `inspect_geotiff` | `tif_path` | `str` | *(bắt buộc)* | Đọc metadata hình học và cấu trúc band |

### Input & Output
- **Input:** GeoTIFF thông thường (thường lưu dạng scanline từ ODM).
- **Output:**
  - File COG `.tif` có internal tiling (`256×256` hoặc `512×512`) và tháp overviews (vd: `[2, 4, 8, 16, 32]`).
  - `validate_cog()` trả về `dict`: `is_valid_cog`, `is_tiled`, `block_shape`, `has_overviews`, `overview_factors`, `driver`, `crs`, `size_mb`.
  - `inspect_geotiff()` trả về `dict`: `path`, `driver`, `width`, `height`, `count`, `crs`, `transform`, `bounds`, `dtypes`, `nodata`, `block_shapes`, `is_tiled`, `overviews`, `size_mb`.

---

## 4. Giai đoạn 3: Máy chủ bản đồ động TiTiler

Triển khai tại [`src/server/titiler_server.py`](../src/server/titiler_server.py).

### Cơ chế hoạt động
- Khởi chạy ứng dụng FastAPI `titiler.application.main.app` trên **Uvicorn** (chạy nền bằng `threading.Thread(..., daemon=True)` khi `background=True`, hoặc chạy foreground qua lệnh `serve`).
- Đọc trực tiếp phần byte cần thiết của file COG qua **HTTP / File Range Request** (`rio-tiler`) và kết xuất tile PNG theo yêu cầu thời gian thực mà không sinh file ảnh tĩnh ra đĩa.

### Tham số đầu vào

| Phương thức | Tham số | Kiểu | Mặc định | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| `TiTilerServer.__init__` | `host` | `str` | `"127.0.0.1"` | Địa chỉ bind |
| | `port` | `int` | `8000` | Cổng HTTP |
| | `log_level` | `str` | `"warning"` | Mức log Uvicorn |
| `start` | `background` | `bool` | `True` | Chạy daemon thread hay chặn tiến trình chính |
| `wait_until_ready` | `timeout` | `float` | `8.0` | Thời gian chờ tối đa (giây), poll mỗi `0.3 s` |
| `get_tile_url_template` | `cog_path` | `str` | *(bắt buộc)* | Chuẩn hóa đường dẫn tuyệt đối |

### Input & Output
- **Input:** Đường dẫn file COG hợp lệ + tọa độ tile WebMercatorQuad `{z}/{x}/{y}`.
- **Output:**
  - Health check: `GET /healthz` → HTTP `200`.
  - Tile URL template: `http://{host}:{port}/cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png?url={abs_cog}` trả về ảnh PNG `256×256`.
  - *Lưu ý phiên bản:* Với `titiler 2.4.1`, endpoint TileJSON là `/cog/{tileMatrixSetId}/tilejson.json` (trong `titiler_server.py`, hàm `get_tilejson()` hiện vẫn gọi đường dẫn cũ `/cog/tilejson.json`).

---

## 5. Giai đoạn 4: Mô hình YOLO, Sliding Window, Rotated NMS & Không gian hóa

Triển khai tại [`src/ai/detector.py`](../src/ai/detector.py) và [`src/ai/georeferencing.py`](../src/ai/georeferencing.py).

### 5.1. Danh sách & cấu hình 5 mô hình YOLO trong dự án

| File trọng số | Tác vụ | Dung lượng | Số lớp | Lớp phương tiện tính trong benchmark | Vai trò / Đặc điểm |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `weights/dronevehicle_yolo11x_obb.pt` *(mặc định)* | `obb` | `113.18 MB` | `1` | `vehicle` | Khung bao xoay OBB + góc hướng `angle_deg`, không nhiễu lớp khác; **lựa chọn chính** |
| `weights/visdrone_yolo26s.pt` | `detect` (HBB) | `19.45 MB` | `11` | `car`, `van`, `truck`, `bus` | Nhanh hơn ~3×, tách rõ `motor`/`pedestrian`/`car`/`van`/`truck`; **á quân tốc độ** |
| `weights/argus_yolo11l_1280.pt` | `detect` (HBB) | `48.92 MB` | `2` | `vehicle` (`human` riêng) | Độ tin cậy xe 4 bánh cao (`78.9–84.7%`), phù hợp đếm người + xe 4 bánh |
| `weights/yolo26s-obb.pt` | `obb` | `20.70 MB` | `15` | `small vehicle`, `large vehicle` | Trọng số DOTA vệ tinh — không phù hợp GSD drone `5 cm/px` |
| `notebooks/yolov8n.pt` | `detect` (HBB) | `6.25 MB` | `80` | `car`, `motorcycle`, `bus`, `truck` | Trọng số COCO mặt đất — độ nhiễu cao trên ảnh nadir |

*(Chi tiết số liệu đo thực nghiệm xem tại [`comparision/yolo_models_comparison.md`](../comparision/yolo_models_comparison.md).)*

### 5.2. Thuật toán Sliding Window Tiling (`YOLOSlidingDetector`)

**Tham số đầu vào:**

| Phương thức | Tham số | Kiểu | Mặc định | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| `__init__` | `model_path` | `str` | `"weights/dronevehicle_yolo11x_obb.pt"` | Tự tìm thêm tương đối theo gốc repo nếu cần |
| | `conf_thresh` | `float` | `0.25` | Truyền vào `model.predict(conf=...)` |
| | `iou_thresh` | `float` | `0.45` | Dùng cho cả `model.predict(iou=...)` và NMS toàn cục |
| | `device` | `Optional[str]` | `None` | `None` = Ultralytics tự chọn (vd: `mps` trên Apple Silicon) |
| `detect` | `raster_path` | `str` | *(bắt buộc)* | File GeoTIFF/COG đầu vào |
| | `window_size` | `int` | `1024` | Cạnh ô cắt pixel |
| | `stride` | `int` | `800` | Bước trượt pixel (chồng lấn ≈ `224/1024 = 21.9%`) |
| | `target_classes` | `Optional[List[int]]` | `None` | Lọc ID lớp (vd: `[3, 4, 5]` cho `car, van, truck` VisDrone) |
| | `output_geojson` | `Optional[str]` | `None` | Nếu truyền đường dẫn sẽ ghi file GeoJSON |
| | `progress_callback` | `Optional[Any]` | `None` | Hàm callback `(processed, total_windows)` |
| | `imgsz` | `Optional[int]` | `640` | Kích thước resize nội bộ của Ultralytics |

**Quy tắc tiền xử lý & lọc ô trống trên từng tile:**
- Bỏ qua tile biên quá nhỏ: `w_actual < 64` hoặc `h_actual < 64`.
- Bỏ qua tile rỗng/nodata: `tile_bands.size == 0` hoặc `np.all(tile_bands == 0)`.
- Chuyển đổi sang RGB `uint8`: lấy 3 band đầu (nếu `band_count >= 3`) hoặc nhân bản band 1 thành 3 kênh; chuẩn hóa `0..255` nếu khác `uint8`.
- Bỏ qua tile viền đen: `tile_rgb.mean() < 5`.
- Tự động phân nhánh: nếu `result.obb` có dữ liệu → trích xuất 4 góc xoay `obb.xyxyxyxy` (`is_obb=True`, tính `angle_deg`); ngược lại trích xuất `result.boxes` (`xyxy`, `is_obb=False`, `angle_deg=None`).

**Input & Output:**
- **Input:** Ảnh raster GeoTIFF / COG (`raster_path`) đọc từng khối trực tiếp từ đĩa qua `rasterio.windows.Window`.
- **Output:** Tuple `(features, summary)`:
  - `features`: `List[Dict[str, Any]]` (danh sách GeoJSON Feature).
  - `summary`: `dict` gồm `raster`, `total_tiles`, `processed_tiles`, `skipped_tiles`, `raw_detections`, `final_detections`, `obb_detections`.

### 5.3. Thuật toán khử trùng lặp không gian (`nms_rotated_detections` & `nms_boxes`)

- **Cấu trúc ứng viên (`DetectionCandidate`):** `corners_px`, `bbox_px`, `score`, `class_name`, `is_obb: bool = False`, `angle_deg: Optional[float] = None`.
- **Thuật toán `nms_rotated_detections(detections, iou_threshold=0.45)`:**
  1. Sắp xếp giảm dần theo `score` và dựng sẵn `shapely.geometry.Polygon(d.corners_px)`.
  2. Chỉ triệt tiêu giữa các ứng viên **cùng `class_name`**.
  3. **Fast AABB overlap guard:** bỏ qua tính giao đa giác nếu 2 hộp bao ngang không chồng lấn.
  4. Nếu có ít nhất một box là OBB → tính **Polygon IoU** qua Shapely (`_polygon_iou`, tự sửa đa giác lỗi bằng `.buffer(0)`); nếu cả hai đều là HBB → tính **AABB IoU** (`_aabb_iou`).
  5. Giữ lại ứng viên có `iou < iou_threshold`.
- **Input:** Danh sách `DetectionCandidate` (hoặc tuple `[gx1, gy1, gx2, gy2, score, class_name]` với `nms_boxes`).
- **Output:** Danh sách đối tượng duy nhất sau khử trùng lặp qua ranh giới các tile.

### 5.4. Biến đổi tọa độ không gian & Tính góc hướng trục (`georeferencing.py`)

- **Chuyển đổi tọa độ (`CoordinateTransformer`):**
  1. **Pixel → Projected CRS (UTM mét):** `x_proj, y_proj = transform @ (px, py)` (ma trận Affine 6 tham số của raster).
  2. **Projected CRS → WGS84 (`EPSG:4326`):** `pyproj.Transformer.from_crs(src_crs_str, "EPSG:4326", always_xy=True).transform(x_proj, y_proj)` (làm tròn `7` chữ số thập phân ≈ `1.1 cm`).
- **Tính góc hướng trục dọc (`compute_orientation_deg(corners_px)`):**
  - Chiếu 4 đỉnh OBB sang hệ tọa độ phẳng (UTM), tìm cạnh dài nhất có vector `(dx, dy)`.
  - Công thức góc phương vị trục dọc trong `[0°, 180°)` tính theo chiều kim đồng hồ từ hướng Bắc địa lý:
    ```python
    angle_deg = round(math.degrees(math.atan2(best_dx, best_dy)) % 180.0, 1)
    ```
- **Cấu trúc Output GeoJSON (`save_geojson`):**
  ```json
  {
    "type": "FeatureCollection",
    "crs": { "type": "name", "properties": { "name": "urn:ogc:def:crs:OGC:1.3:CRS84" } },
    "features": [
      {
        "type": "Feature",
        "id": 1,
        "geometry": {
          "type": "Polygon",
          "coordinates": [[[lon1, lat1], [lon2, lat2], [lon3, lat3], [lon4, lat4], [lon1, lat1]]]
        },
        "properties": {
          "id": 1,
          "class": "vehicle",
          "confidence": 88.2,
          "center_lon": 106.1234567,
          "center_lat": 10.1234567,
          "bbox_pixel": [x1, y1, x2, y2],
          "is_obb": true,
          "angle_deg": 135.4,
          "obb_corners_pixel": [[px1, py1], [px2, py2], [px3, py3], [px4, py4]]
        }
      }
    ]
  }
  ```
  *(Các trường `is_obb`, `angle_deg`, `obb_corners_pixel` chỉ được thêm khi có dữ liệu OBB. Giá trị `confidence` được nhân `100` và làm tròn `1` chữ số thập phân.)*

---

## 6. Giai đoạn 5: Trực quan hóa WebGIS

Triển khai tại [`src/webgis/folium_map.py`](../src/webgis/folium_map.py) và [`src/webgis/leaflet_exporter.py`](../src/webgis/leaflet_exporter.py).

### Tham số đầu vào

| Hàm | Tham số | Kiểu | Mặc định | Ghi chú |
| :--- | :--- | :--- | :--- | :--- |
| `get_cog_bounds_wgs84` | `cog_path` | `str` | *(bắt buộc)* | Trả về `(min_lat, min_lon, max_lat, max_lon)` |
| `create_folium_map` | `cog_path` | `str` | *(bắt buộc)* | File COG để tính bounds & tạo Tile URL |
| | `geojson_data` | `Optional[Union[str, Dict]]` | `None` | Đường dẫn hoặc dict GeoJSON |
| | `titiler_port` | `int` | `8000` | Cổng TiTiler |
| | `titiler_host` | `str` | `"127.0.0.1"` | Host TiTiler |
| | `zoom_start` | `int` | `18` | Mức zoom ban đầu (trước `fit_bounds`) |
| `export_leaflet_html` | `cog_path` | `str` | *(bắt buộc)* | File COG |
| | `geojson_data` | `Optional[Union[str, Dict]]` | `None` | Đường dẫn hoặc dict GeoJSON |
| | `output_html` | `str` | `"webmap.html"` | Đường dẫn file HTML5 xuất ra |
| | `titiler_port` | `int` | `8000` | Cổng TiTiler |
| | `titiler_host` | `str` | `"127.0.0.1"` | Host TiTiler |
| | `title` | `str` | `"🛰️ UAV GeoAI WebMap"` | Tiêu đề trang HTML |

### Cấu hình hiển thị & Input / Output
- **Cấu hình mặc định:** `maxZoom = 24`, lớp nền OpenStreetMap, viền polygon `#ff1744` (`fillOpacity = 0.15`), `LayerControl` góc trên phải (`collapsed = False`), tự động `fitBounds` theo biên raster. Popup tự động bổ sung dòng **Hướng trục (`angle_deg°`)** khi feature có thuộc tính `angle_deg`.
- **Input:** Đường dẫn file COG, dữ liệu vector GeoJSON, host/port TiTiler.
- **Output:** Đối tượng `folium.Map` (cho Jupyter) hoặc file HTML5 độc lập `webmap.html` dùng Leaflet `1.9.4` CDN.

---

## 7. Thuật toán đo lường & kiểm chứng trong Benchmark (`comparision/`)

| Hạng mục | Thuật toán / Hàm chính | Tham số chính | Output |
| :--- | :--- | :--- | :--- |
| **Chiếu lại lưới chung** | `rasterio.warp.reproject` (`Resampling.bilinear`) | Độ phân giải `0.25 m/px`, giao vùng hợp lệ hai ảnh UTM | Hai ảnh xám + alpha mask cùng lưới |
| **Ước lượng độ lệch & trôi tỷ lệ** | SIFT / ORB + `cv2.BFMatcher` + `cv2.estimateAffinePartial2D(..., cv2.RANSAC)` | SIFT `nfeatures=5000`, Lowe ratio `0.72`, `ransacReprojThreshold=2.0` | Số inliers, `ΔE`, `ΔN`, độ lệch ngang TB/TV (m), `scale`, `rotation` |
| **Tương quan pha** | FFT Phase Correlation | Chạy trên ảnh xám vùng chồng lấp | Độ lệch `(ΔE, ΔN)` & `response` |
| **Khớp tâm phương tiện** | Ghép cặp tham lam (greedy nearest-neighbor) | Bán kính tối đa `15 m`, dùng `dronevehicle_yolo11x_obb.pt` | Số cặp khớp & độ lệch tâm trung vị (m) |
| **Sai số trắc địa** | OpenSfM statistics (`opensfm/stats/stats.json`) | Neo bằng 5 GCP (25 quan sát) | `RMSE X/Y/XY/Z/3D`, `CE90`, `LE90`, `reprojection_error_pixels` |

---

## 8. Bảng tóm tắt luồng Input ➔ Thuật toán / Tham số chính ➔ Output

| Giai đoạn | Thuật toán / Mô hình chính | Tham số mặc định cốt lõi | Input | Output |
| :---: | :--- | :--- | :--- | :--- |
| **1** | OpenDroneMap (OpenSfM + BA + MVS) | `opendronemap/odm:latest`, `end_with="odm_orthophoto"`, `--cog`, `--dsm`, *(tuỳ chọn `--gcp`)* | Ảnh UAV EXIF + `gcp_list.txt` | `odm_orthophoto.tif`, `dsm.tif`, `opensfm/stats/stats.json` |
| **2** | `rio-cogeo` → `gdal_translate` → Docker ODM | `blocksize=256`, `compression="DEFLATE"` | GeoTIFF scanline | `odm_orthophoto_cog.tif` + báo cáo `validate_cog` |
| **3** | TiTiler (`FastAPI` + `Uvicorn` + `rio-tiler`) | `host="127.0.0.1"`, `port=8000`, `background=True`, `timeout=8.0` | COG + `{z}/{x}/{y}` | Dynamic XYZ PNG Tiles `256×256` |
| **4** | `dronevehicle_yolo11x_obb.pt` + Sliding Window + Shapely Rotated NMS + Affine/`pyproj` | `window=1024`, `stride=800`, `imgsz=640`, `conf=0.25`, `iou=0.45`, `target_classes=None` | COG raster | `detections.geojson` (`CRS84`, Polygon OBB + `angle_deg`) |
| **5** | Leaflet `1.9.4` / Folium | `maxZoom=24`, `zoom_start=18`, viền `#ff1744`, `fillOpacity=0.15` | COG + GeoJSON + TiTiler URL | `folium.Map` / `webmap.html` |

# Hướng Dẫn Chạy Nhanh Pipeline UAV-WebGIS-AI

Toàn bộ lệnh dưới đây được viết trên **1 dòng duy nhất** để copy-paste trực tiếp trong `zsh` mà không gặp lỗi nối dòng `\`. **Không dùng `sudo`** khi chạy `scripts/odm.sh` với Colima.

---

## 0. Chuẩn bị môi trường (chạy 1 lần mỗi phiên)

```bash
cd /Users/dinhtronganh/Documents/Github/UAV-WebGIS-AI
source .venv/bin/activate
colima status
```

*(Nếu Colima chưa chạy, khởi động lại bằng: `colima start`.)*

---

## Cách 1: Chạy từng bước qua CLI

### Bước 0 — Kiểm tra dataset & GCP

```bash
python main.py odm-check datasets/sheffield_cross_mini_with_gcp
```

### Bước 1 — Ghép ảnh trực giao bằng OpenDroneMap *(chỉ cần khi chạy từ ảnh UAV thô)*

```bash
# Bản CÓ GCP (thêm --rerun-all vào cuối nếu muốn dựng lại từ đầu)
bash scripts/odm.sh datasets/sheffield_cross_mini_with_gcp --gcp /datasets/project/gcp_list.txt --end-with odm_orthophoto --fast-orthophoto --orthophoto-resolution 5 --max-concurrency 4 --cog

# Bản KHÔNG GCP (chỉ dùng GPS EXIF)
bash scripts/odm.sh datasets/sheffield_cross_mini_no_gcp --end-with odm_orthophoto --fast-orthophoto --orthophoto-resolution 5 --max-concurrency 4 --cog
```

> **Lưu ý:** Dòng cảnh báo `mkdir -p failed for path /.config/matplotlib: [Errno 13] Permission denied: '/.config'` bên trong container ODM chỉ là warning vô hại — Matplotlib tự dùng `/tmp/matplotlib-...` và ODM vẫn chạy bình thường.

*(Với `drone_dataset_brighton_beach-master` và `Aerial234`, ảnh trực giao + COG đã có sẵn nên có thể bỏ qua Bước 1 & Bước 2.)*

### Bước 2 — Chuyển đổi & xác thực COG

```bash
python main.py cog-convert datasets/sheffield_cross_mini_with_gcp/odm_orthophoto/odm_orthophoto.tif -o datasets/sheffield_cross_mini_with_gcp/odm_orthophoto/odm_orthophoto_cog.tif
```

### Bước 3 — Nhận diện đối tượng bằng YOLO & xuất GeoJSON

```bash
# Mặc định: DroneVehicle YOLO11x-OBB (khung bao xoay + góc hướng angle_deg)
python main.py detect datasets/sheffield_cross_mini_with_gcp/odm_orthophoto/odm_orthophoto_cog.tif --model weights/dronevehicle_yolo11x_obb.pt --window-size 1024 --stride 800 --imgsz 640 --conf 0.25 -o runs/demo_detections.geojson

# Tùy chọn nhanh gấp 3× (HBB, lọc car/van/truck trên VisDrone)
python main.py detect Aerial234/odm_orthophoto/odm_orthophoto_cog.tif --model weights/visdrone_yolo26s.pt --window-size 1024 --stride 800 --imgsz 640 --conf 0.25 --classes 3,4,5 -o runs/demo_visdrone.geojson

# Test nhanh trên Brighton Beach
python main.py detect drone_dataset_brighton_beach-master/odm_orthophoto/odm_orthophoto_cog.tif --model weights/dronevehicle_yolo11x_obb.pt --window-size 1024 --stride 800 --imgsz 640 --conf 0.25 -o runs/demo_brighton.geojson
```

### Bước 4 — Xuất bản đồ WebGIS Leaflet HTML

```bash
python main.py webmap datasets/sheffield_cross_mini_with_gcp/odm_orthophoto/odm_orthophoto_cog.tif --geojson runs/demo_detections.geojson -o runs/demo_webmap.html --port 8000
```

### Bước 5 — Khởi chạy TiTiler & mở bản đồ xem kết quả

Terminal 1 *(giữ mở để trình duyệt tải ảnh trực giao từ COG)*:

```bash
python main.py serve --port 8000
```

Terminal 2:

```bash
open runs/demo_webmap.html
```

---

## Cách 2: Chạy trọn gói 1 lệnh (`run-all`)

Gộp Bước 2 → 4 thành 1 lệnh (sau đó chạy `python main.py serve --port 8000` để mở file HTML trên trình duyệt):

```bash
# Brighton Beach (demo nhanh nhất)
python main.py run-all -d drone_dataset_brighton_beach-master --output-geojson runs/demo_brighton.geojson --output-html runs/demo_brighton.html

# Aerial234 (khuôn viên rộng, 223 phương tiện OBB)
python main.py run-all -d Aerial234 --output-geojson runs/demo_aerial234.geojson --output-html runs/demo_aerial234.html

# Sheffield Cross Mini (có GCP)
python main.py run-all -d datasets/sheffield_cross_mini_with_gcp --output-geojson runs/demo_sheffield_gcp.geojson --output-html runs/demo_sheffield_gcp.html
```

---

## Cách 3: Chạy trên Jupyter Notebook

```bash
jupyter notebook notebooks/TH_WebODM_TiTiler_YOLO_WebMap.ipynb
```

1. Chọn kernel **`uav-webgis-ai`** hoặc **`python3`** (thuộc `.venv` của dự án).
2. Tại **Cell 04 (Bước 1)**, chọn dataset qua biến `DATASET_NAME`:
   - `"drone_dataset_brighton_beach-master"` *(mặc định, demo nhanh)*
   - `"Aerial234"`
   - `"datasets/sheffield_cross_mini_with_gcp"`
3. Chạy tuần tự **Cell 02 → Cell 16** (`Shift + Enter`).
4. **Lưu ý:** Nếu trước đó đang chạy `python main.py serve --port 8000` ở terminal, nhấn `Ctrl + C` để tắt trước khi chạy **Cell 10** tránh trùng cổng `8000`.

---

## Lệnh tiện ích bổ sung

```bash
# So sánh kích thước, GSD và tọa độ góc giữa bản Không GCP và Có GCP
gdalinfo datasets/sheffield_cross_mini_no_gcp/odm_orthophoto/odm_orthophoto.tif | grep -E "Size is|Pixel Size|Origin|Corner|Upper Left|Lower Right"
gdalinfo datasets/sheffield_cross_mini_with_gcp/odm_orthophoto/odm_orthophoto.tif | grep -E "Size is|Pixel Size|Origin|Corner|Upper Left|Lower Right"

# Chạy bộ unit test
python -m unittest discover -s tests -v
```

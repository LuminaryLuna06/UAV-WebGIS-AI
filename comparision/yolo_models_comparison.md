# So Sánh Các Mô Hình YOLO

Benchmark thực nghiệm cả 5 bộ trọng số YOLO trong repository thông qua `YOLOSlidingDetector` (`src/ai/detector.py`).

## Thiết lập Benchmark

- **Thiết bị:** `mps` (PyTorch `2.15.0`)
- **Tham số:** `conf=0.25`, `iou=0.45`, `window_size=1024`, `stride=800`, `imgsz=640`
- **Đơn vị độ tin cậy:** phần trăm (`0–100%`), đồng nhất với `create_geojson_feature` trong `src/ai/georeferencing.py`
- **Dữ liệu raster:**
  - **Brighton Beach:** `2513×2416` px, GSD `5.0 cm/px`, `10` tile hoạt động (`2` tile bỏ qua)
  - **Aerial234:** `11230×9509` px, GSD `5.0 cm/px`, `147` tile hoạt động (`21` tile bỏ qua)
- **Các lớp được tính là phương tiện (`Vehicle`) theo từng mô hình:**
  - `dronevehicle_yolo11x_obb.pt`: `vehicle` (gồm cả xe 4 bánh và xe 2 bánh)
  - `yolo26s-obb.pt`: `small vehicle`, `large vehicle`
  - `visdrone_yolo26s.pt`: `car`, `van`, `truck`, `bus` (`motor`/`bicycle`/`tricycle` tính vào nhóm khác ngoài xe 4 bánh)
  - `argus_yolo11l_1280.pt`: `vehicle`
  - `yolov8n.pt`: `car`, `motorcycle`, `bus`, `truck`

## Kết quả So Sánh Trực Tiếp

### Brighton Beach (10 tile hoạt động)

| Mô hình | Dung lượng (MB) | Tác vụ | Số lớp | Thời gian (s) | ms/tile | Tổng | OBB | Phương tiện | Khác | Độ tin cậy TB (%) | Phân bố lớp |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `dronevehicle_yolo11x_obb.pt` | 113.18 | `obb` | 1 | 3.72* | 371.6* | 6 | 6 | **6** | 0 | 76.1 | `vehicle: 6` |
| `yolo26s-obb.pt` | 20.70 | `obb` | 15 | 1.57 | 156.6 | 0 | 0 | **0** | 0 | — | *(không có)* |
| `visdrone_yolo26s.pt` | 19.45 | `detect` | 11 | **0.52** | **51.6** | 7 | 0 | **7** | 0 | 70.2 | `car: 6, van: 1` |
| `argus_yolo11l_1280.pt` | 48.92 | `detect` | 2 | 1.34 | 134.0 | 8 | 0 | **6** | 2 | 71.2 (veh 84.7) | `vehicle: 6, human: 2` |
| `yolov8n.pt` | 6.25 | `detect` | 80 | 0.91 | 91.1 | 4 | 0 | **0** | 4 | 47.3 | `frisbee: 2, donut: 1, person: 1` |

*\*Bao gồm thời gian khởi động (warmup) MPS kernel ở lần chạy mô hình đầu tiên.*

### Aerial234 (147 tile hoạt động)

| Mô hình | Dung lượng (MB) | Tác vụ | Số lớp | Thời gian (s) | ms/tile | Tổng | OBB | Phương tiện | Khác | Độ tin cậy TB (%) | Các lớp chính |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `dronevehicle_yolo11x_obb.pt` | 113.18 | `obb` | 1 | 18.29 | 124.4 | 223 | 223 | **223** | 0 | 58.1 | `vehicle: 223` (ô tô + xe máy/xe có bạt che) |
| `yolo26s-obb.pt` | 20.70 | `obb` | 15 | 6.14 | 41.8 | 30 | 30 | **11** | 19 | 59.1 (veh 44.0) | `tennis court: 9, ship: 9, large veh: 8, small veh: 3, plane: 1` |
| `visdrone_yolo26s.pt` | 19.45 | `detect` | 11 | 5.95 | 40.5 | 365 | 0 | **70** | 295 | 48.6 (veh 68.5) | `pedestrian: 160, motor: 111, car: 50, bicycle: 16, van: 11, truck: 9` |
| `argus_yolo11l_1280.pt` | 48.92 | `detect` | 2 | 10.45 | 71.1 | 292 | 0 | **61** | 231 | 57.9 (veh 78.9) | `human: 231, vehicle: 61` |
| `yolov8n.pt` | 6.25 | `detect` | 80 | **4.77** | **32.5** | 61 | 0 | **1** | 60 | 40.7 (veh 41.4) | `broccoli: 17, umbrella: 8, potted plant: 8, kite: 6, car: 1` |

*Kiểm tra chéo:* Số lượng phát hiện của `dronevehicle_yolo11x_obb.pt` khớp hoàn toàn với `runs/obb_brightonbeach.geojson` (`6`) và `runs/obb_aerial234.geojson` (`223`). Kiểm tra trực quan các hộp có độ tin cậy cao nhưng không trùng khớp với baseline HBB (kích thước trung vị `1.48×0.66 m`) xác nhận phần lớn là xe máy/xe tay ga, xe có bạt che và một số xe tải bị HBB bỏ sót thay vì nhiễu giả. Các file có sẵn trước đó như `runs/aerial234_argus_yolo11l_1280.geojson` (`66` veh / `379` human) và `runs/aerial234_visdrone_yolo26s.geojson` (`82` xe 4 bánh / `521` khác) được sinh từ các lần chạy cũ với bộ tham số khác.

## Ảnh minh chứng trực quan

### 1. So sánh 5 mô hình trên Brighton Beach (khớp 100% kết quả full-raster)

![So sánh 5 mô hình YOLO trên Brighton Beach](./images/yolo_brighton_5models_grid.png)

*Ghi chú:* Ảnh gốc (góc trái trên) làm tham chiếu trực quan. `dronevehicle_yolo11x_obb.pt` bám sát các xe đỗ chéo bằng đa giác xoay xanh lá kèm góc hướng (`angle°`); `visdrone_yolo26s.pt` và `argus_yolo11l_1280.pt` dùng HBB ngang; `yolo26s-obb.pt` bỏ sót toàn bộ; `yolov8n.pt` chỉ sinh nhiễu đỏ (`frisbee`/`person`).

### 2. Cận cảnh bãi xe đông phương tiện trên Aerial234 (OBB vs HBB)

![Cận cảnh OBB vs HBB trên Aerial234](./images/yolo_aerial234_zoom_comparison.png)

*Ghi chú:* Trên bãi xe máy mật độ cao (`1024×768 px`), `dronevehicle_yolo11x_obb.pt` bắt trọn `74` phương tiện bằng khung xoay không nuốt nhau, `visdrone_yolo26s.pt` tách rõ `50` xe máy (`motor`), trong khi `argus_yolo11l_1280.pt` nhận nhầm `46` xe máy thành `human`, `yolo26s-obb.pt` đạt `0`, và `yolov8n.pt` nhận nhầm mái nhà thành `umbrella`.

### 3. Biểu đồ tổng hợp số lượng phát hiện, tốc độ & độ tin cậy

![Biểu đồ tổng hợp số lượng phát hiện và tốc độ](./images/yolo_metrics_chart.png)

## Kết luận

- **Lựa chọn chính tốt nhất — `weights/dronevehicle_yolo11x_obb.pt`:** Phù hợp nhất cho UAV-WebGIS-AI. Đây là mô hình duy nhất trả về **khung bao xoay OBB chuẩn xác kèm góc hướng (`angle_deg`)**, hoàn toàn không nhiễu lớp ngoài phương tiện, và đạt độ phủ (recall) phương tiện cao nhất (kể cả xe đỗ xéo và xe máy). Đánh đổi: kích thước lớn nhất (`113.2 MB`) và chậm nhất (`124.4 ms/tile`, chậm hơn VisDrone ~3×), gộp chung ô tô và xe máy vào một nhãn `vehicle`, thỉnh thoảng bỏ sót xe tối màu trong vùng bóng râm.
- **Á quân / Thay thế tốc độ cao — `weights/visdrone_yolo26s.pt`:** Tối ưu khi cần **tốc độ nhanh gấp 3× (`40.5 ms/tile`, `19.5 MB`)**, **phân lớp chi tiết** (`car`, `van`, `truck`, `motor`, `pedestrian`), hoặc tách riêng xe 4 bánh (`70`) và xe máy (`111`). Đánh đổi: chỉ xuất HBB trục ngang (không có góc xoay).
- **Lựa chọn theo ngữ cảnh — `weights/argus_yolo11l_1280.pt`:** Độ tin cậy cho xe 4 bánh cao nhất (`78.9–84.7%`) với lược đồ nhãn đơn giản `human`/`vehicle`, hữu ích cho tìm kiếm cứu nạn hoặc đếm người + xe, nhưng chậm hơn VisDrone (`71.1 ms/tile`) và không có OBB.
- **Lý do các mô hình còn lại kém phù hợp:**
  - `weights/yolo26s-obb.pt` (DOTA): Huấn luyện cho ảnh vệ tinh độ cao; ở GSD drone `5 cm/px` mô hình phát hiện `0` đối tượng trên Brighton Beach và chỉ `11` phương tiện trên Aerial234, đồng thời nhận nhầm công trình đô thị thành `ship`/`tennis court`/`plane`.
  - `notebooks/yolov8n.pt` (COCO): Góc nhìn mặt đất không phù hợp với ảnh trực giao nhìn thẳng đứng (nadir) (`0` phương tiện trên Brighton Beach, `1` trên Aerial234; `98%` là nhiễu giả như nhận nhầm tán cây thành `broccoli`).

Dữ liệu thô: [`yolo_benchmark.json`](./yolo_benchmark.json).

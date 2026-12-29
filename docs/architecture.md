# 🛰️ SƠ ĐỒ & BÁO CÁO KIẾN TRÚC LUỒNG HOẠT ĐỘNG TOÀN DIỆN
## Dự án: UAV-WebGIS-AI (WebODM ➔ COG ➔ TiTiler ➔ YOLO OBB/HBB ➔ Leaflet JS)
**Điểm thực thi chính:** Modular CLI [`main.py`](../main.py) / [`src/pipeline.py`](../src/pipeline.py) và Notebook [`TH_WebODM_TiTiler_YOLO_WebMap.ipynb`](../notebooks/TH_WebODM_TiTiler_YOLO_WebMap.ipynb)

---

## 1. Sơ đồ luồng hoạt động tổng thể (End-to-End Workflow Architecture)

Dưới đây là sơ đồ chi tiết biểu diễn luồng dữ liệu, quá trình xử lý và sự tương tác giữa 5 khối công nghệ trong hệ thống:

```mermaid
flowchart TD
    %% Khối dữ liệu đầu vào
    subgraph S0["Giai đoạn 0: Dữ liệu đầu vào"]
        A1["Tập ảnh UAV con (.JPG/.TIF) có thẻ GPS EXIF"]
        A2["File điểm khống chế mặt đất gcp_list.txt (Tùy chọn)"]
    end

    %% Khối xử lý trắc địa
    subgraph S1["Giai đoạn 1: Ghép ảnh trực giao (WebODM / ODM CLI)"]
        B1["Nhận diện điểm tương đồng SfM & Trích xuất GPS"]
        B2["Bundle Adjustment (Cân chỉnh hình học với GCP)"]
        B3["Xuất ảnh trực giao odm_orthophoto.tif (GeoTIFF)"]
        B1 --> B2 --> B3
    end

    %% Khối chuẩn hóa COG
    subgraph S2["Giai đoạn 2: Tối ưu hóa COG & Metadata (rio-cogeo / GDAL / Rasterio)"]
        C1["Đọc CRS, Transform, Bounds bằng rasterio"]
        C2["Chuyển đổi sang COG: rio-cogeo (ưu tiên) / gdal_translate / Docker ODM"]
        C3["Tạo cấu trúc Tiling 256x256 / 512x512 & Kim tự tháp Overviews"]
        C4[("File odm_orthophoto_cog.tif")]
        C1 --> C2 --> C3 --> C4
    end

    %% Khối phục vụ bản đồ động
    subgraph S3["Giai đoạn 3: Phục vụ Tile động (TiTiler Dynamic Tile Server)"]
        D1["Khởi chạy Uvicorn / TiTiler trong Background Daemon Thread"]
        D2["Nhận HTTP Range Request từ Webmap"]
        D3["Render XYZ Tile trực tiếp từ COG trong bộ nhớ RAM"]
        D4["Endpoint: /cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png"]
        D1 --> D2 --> D3 --> D4
    end

    %% Khối AI & Chuyển đổi tọa độ
    subgraph S4["Giai đoạn 4: Nhận diện & Không gian hóa (YOLO OBB/HBB + Shapely + Pyproj)"]
        E1["Cắt ô trượt Sliding Window (1024x1024, stride 800, imgsz 640)"]
        E2["Inference OBB/HBB (dronevehicle_yolo11x_obb.pt mặc định)"]
        E3["Rotated Polygon NMS (nms_rotated_detections, Shapely IoU)"]
        E4["Biến đổi Affine 4 góc OBB/HBB & tính góc hướng trục (angle_deg): Pixel -> UTM"]
        E5["Chuyển đổi hệ tọa độ: UTM -> WGS84 Lat/Lon (EPSG:4326)"]
        E6[("detections.geojson (is_obb, angle_deg, obb_corners_pixel)")]
        E1 --> E2 --> E3 --> E4 --> E5 --> E6
    end

    %% Khối WebGIS
    subgraph S5["Giai đoạn 5: Trực quan hóa WebGIS (Leaflet JS / Folium)"]
        F1["Lớp nền Base: OpenStreetMap (OSM)"]
        F2["Lớp Raster: Ảnh trực giao UAV từ TiTiler / Base64"]
        F3["Lớp Vector: Đa giác OBB/HBB & góc hướng trục từ detections.geojson"]
        F4["Webmap tương tác: Zoom sâu, Popup thông tin, Layer Control"]
        F1 --> F4
        F2 --> F4
        F3 --> F4
    end

    %% Luồng liên kết giữa các giai đoạn
    A1 --> B1
    A2 --> B2
    B3 --> C1
    C4 --> D2
    C4 --> E1
    D4 --> F2
    E6 --> F3
```

---

## 2. Sơ đồ tương tác tuần tự (Sequence Diagram)

Sơ đồ thể hiện luồng dữ liệu theo trục thời gian giữa người dùng, kernel Jupyter và các dịch vụ nền:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng (CLI / Notebook)
    participant Pipeline as UAVPipeline / Kernel (Python)
    participant ODM as OpenDroneMap (Docker)
    participant TiTiler as TiTiler Server (Port 8000)
    participant YOLO as YOLO Engine (OBB/HBB)
    participant Leaflet as Leaflet Webmap (Browser/Folium)

    Note over User,Pipeline: Bước 0 & 1: Dựng ảnh trực giao
    User->>Pipeline: Thực thi CLI / Cell kiểm tra ODM & Dữ liệu
    Pipeline->>ODM: docker run opendronemap/odm (Images + gcp_list.txt)
    ODM-->>Pipeline: Xuất file odm_orthophoto.tif (GeoTIFF)

    Note over User,Pipeline: Bước 2: Chuẩn hóa COG
    Pipeline->>Pipeline: Đọc GeoTransform, CRS bằng rasterio
    Pipeline->>Pipeline: rio-cogeo / gdal_translate (tạo tile nội bộ & Overview)
    Pipeline-->>Pipeline: Xuất odm_orthophoto_cog.tif

    Note over User,TiTiler: Bước 3: Phục vụ Tile động
    Pipeline->>TiTiler: Khởi chạy uvicorn trong Background Daemon Thread
    Pipeline->>TiTiler: GET /cog/WebMercatorQuad/tilejson.json?url=...
    TiTiler-->>Pipeline: Trả về Metadata, Bounds, Tile URL Template

    Note over User,YOLO: Bước 4: Nhận diện OBB/HBB & Đổi tọa độ
    Pipeline->>YOLO: Tải mô hình mặc định dronevehicle_yolo11x_obb.pt
    loop Mỗi cửa sổ Sliding Window (1024x1024, stride 800, overlap ~22%)
        Pipeline->>Pipeline: Cắt tile từ COG (imgsz=640)
        Pipeline->>YOLO: predict(tile_img, conf=0.25, iou=0.45)
        YOLO-->>Pipeline: Trả về đa giác OBB 4 góc hoặc HBB cục bộ
    end
    Pipeline->>Pipeline: Rotated Polygon NMS (Shapely) + compute_orientation_deg (angle_deg)
    Pipeline->>Pipeline: Affine Transform 4 góc: Pixel -> UTM -> WGS84
    Pipeline->>Pipeline: Ghi file detections.geojson (is_obb, angle_deg, obb_corners_pixel)

    Note over User,Leaflet: Bước 5: Chiếu Webmap đa tầng
    Pipeline->>Leaflet: Khởi tạo Map(center_lat, center_lon)
    Leaflet->>Leaflet: Tải Base Layer: OpenStreetMap
    Leaflet->>TiTiler: Yêu cầu Tile ảnh theo mức zoom: /{z}/{x}/{y}.png
    TiTiler-->>Leaflet: Trả về ảnh phân mảnh 256x256 (từ COG)
    Leaflet->>Pipeline: Nạp detections.geojson (Đa giác OBB xoay & popup angle_deg)
    Leaflet-->>User: Bản đồ tương tác hoàn chỉnh (Zoom/Pan/Popup)
```

---

## 3. Sơ đồ chi tiết 3 luồng xử lý trọng tâm

### 3.1. Luồng chuyển đổi và tối ưu hóa COG (Cloud Optimized GeoTIFF)
Khác với GeoTIFF truyền thống yêu cầu tải toàn bộ file về máy, COG cho phép máy chủ chỉ đọc đúng phần byte cần thiết qua HTTP GET Range Requests:

```mermaid
flowchart LR
    InGeoTIFF["GeoTIFF thường<br>(odm_orthophoto.tif)"] --> Converter["Bộ chuyển đổi 3 tầng:<br>1. rio-cogeo (ưu tiên)<br>2. gdal_translate cục bộ<br>3. Docker ODM (gdal_translate)"]
    Converter --> Tile256["Cắt khối ô (Tiling Block: 256x256 / 512x512)"]
    Converter --> Overviews["Tạo tháp ảnh đa tỷ lệ (Decimation: 2, 4, 8, 16...)"]
    Tile256 --> OutCOG[("odm_orthophoto_cog.tif")]
    Overviews --> OutCOG
    OutCOG --> Check["Rasterio kiểm tra:<br>- cog.block_shapes<br>- cog.overviews"]
```

---

### 3.2. Luồng cắt ô trượt (Sliding Window) & Chuyển đổi hệ tọa độ Pixel ➔ WGS84
Do ảnh viễn thám có kích thước khổng lồ (hàng chục nghìn pixel), việc nén toàn bộ ảnh vào kích thước $640\times 640$ của YOLO sẽ làm mất chi tiết vật thể nhỏ. Kỹ thuật Sliding Window kết hợp ma trận biến đổi tọa độ giải quyết triệt để thách thức này:

```mermaid
sequenceDiagram
    autonumber
    actor Caller as Pipeline / Notebook
    participant Raster as Rasterio (COG)
    participant YOLO as YOLO Engine (OBB/HBB)
    participant NMS as Rotated NMS (Shapely)
    participant Affine as Affine Transform & Bearing
    participant Pyproj as Pyproj Transformer (EPSG:4326)
    participant GeoJSON as detections.geojson

    Caller->>Raster: Quét cửa sổ Window(x_offset, y_offset, 1024, 1024)
    Raster-->>Caller: Ma trận ảnh tile_rgb (step=800, chồng lấn ~21.9%)
    Caller->>YOLO: Dự đoán vật thể (imgsz=640, conf >= 0.25, iou=0.45)
    YOLO-->>Caller: Trả về 4 góc OBB xoay (xyxyxyxy) hoặc HBB cục bộ
    Caller->>NMS: Khử trùng lặp toàn cục (AABB guard + Shapely polygon IoU)
    NMS-->>Caller: Danh sách DetectionCandidate duy nhất (giữ xe đỗ chéo song song)
    Caller->>Affine: Chiếu 4 góc toàn cục [x_offset+px, y_offset+py] & tính angle_deg [0°, 180°)
    Affine-->>Caller: Tọa độ phẳng thực tế (Projected CRS, ví dụ: UTM Zone)
    Caller->>Pyproj: Transform(X_proj, Y_proj)
    Pyproj-->>Caller: Tọa độ địa lý chuẩn [Longitude, Latitude]
    Caller->>GeoJSON: Đóng gói Feature (Polygon + is_obb, angle_deg, obb_corners_pixel)
```

---

### 3.3. Luồng kiến trúc xếp lớp WebGIS (Layer Stacking)
Bản đồ tương tác được xây dựng theo kiến trúc xếp chồng 3 tầng dữ liệu đồng bộ hệ quy chiếu:

```text
┌────────────────────────────────────────────────────────────────────────┐
│ [Lớp 3 - Vector Top Layer]                                             │
│ Đa giác OBB xoay / HBB màu đỏ kèm Tooltip & Popup góc hướng (angle_deg)│
│ Nguồn: detections.geojson (Tọa độ WGS84 EPSG:4326)                     │
├────────────────────────────────────────────────────────────────────────┤
│ [Lớp 2 - Raster Overlay Layer]                                         │
│ Ảnh trực giao UAV độ nét cao (GSD ~5cm/pixel)                          │
│ Nguồn: TiTiler Dynamic XYZ Tile Template (/cog/tiles/.../{z}/{x}/{y}) │
├────────────────────────────────────────────────────────────────────────┤
│ [Lớp 1 - Base Map Layer]                                               │
│ Bản đồ giao thông / đường phố toàn cầu                                 │
│ Nguồn: OpenStreetMap Tile Server                                       │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Phân tích chi tiết từng Bước (Step-by-Step Breakdown)

### Bước 0: Chuẩn bị môi trường & Thư viện (Cell 1 – 2)
* **Mục đích:** Thiết lập các thư viện cốt lõi cho cả 3 phân nhánh: GIS, Web Service và AI.
* **Các thư viện chính:**
  * `rasterio`, `pyproj` & `shapely`: Đọc ma trận Affine, hệ quy chiếu địa lý (CRS), chuyển đổi hệ tọa độ không gian và tính IoU đa giác cho Rotated NMS.
  * `rio-cogeo`: Chuyển đổi GeoTIFF sang chuẩn Cloud Optimized GeoTIFF (COG) trực tiếp trong Python.
  * `titiler.core`, `titiler.application`, `fastapi` & `uvicorn`: Cung cấp dịch vụ Tile Server động chuẩn OGC/Slippy Map.
  * `ultralytics`: Mô hình thị giác máy tính YOLO11-OBB / HBB (hỗ trợ cả các trọng số YOLOv8/YOLO26 tương thích).
  * `click`: Xây dựng giao diện dòng lệnh CLI (`main.py` / `src/cli.py`).
  * `folium`: Cầu nối hiển thị bản đồ Leaflet JS trực tiếp trong cell output của Jupyter Notebook.

---

### Bước 1: Ghép ảnh trực giao với WebODM (Cell 3 – 4)
* **Đầu vào (Input):**
  * Thư mục `images/`: Chứa các bức ảnh đơn lẻ chụp nối tiếp từ flycam, mang tọa độ GPS trong thẻ EXIF.
  * File `gcp_list.txt` (Điểm khống chế mặt đất): Danh sách các điểm đo đạc thực địa bằng máy GNSS RTK 2 tần số (sai số dưới 2 cm).
* **Quá trình xử lý:**
  * Thuật toán **SfM (Structure from Motion)** tìm điểm đồng dạng giữa các ảnh chồng phủ.
  * **Bundle Adjustment kèm GCP:** Nạp trực tiếp GCP vào quá trình tính toán để tối ưu hóa đồng thời tham số góc xoay camera và tọa độ 3D, loại bỏ hiện tượng uốn cong lòng chảo (*doming effect*).
* **Đầu ra (Output):** `odm_orthophoto.tif` – Ảnh trực giao có độ chính xác vị trí và tỷ lệ đồng nhất trên toàn bộ bề mặt.

---

### Bước 2: Trích xuất chuẩn tọa độ & Chuyển đổi sang COG (Cell 5 – 8)
* **Đọc Metadata địa lý bằng Rasterio:**
  * Trích xuất **CRS**: Hệ tọa độ phẳng UTM (ví dụ: `EPSG:32615` - UTM Zone 15N hoặc `EPSG:32611` - UTM Zone 11N).
  * Trích xuất **GeoTransform Matrix**: Ma trận Affine 6 tham số xác định tọa độ gốc (Top-Left) và kích thước mặt đất của mỗi pixel ($dx, dy$).
  * Trích xuất **Bounding Box**: Tọa độ góc giới hạn khu vực bay chụp, đổi sang WGS84 kinh/vĩ độ (`EPSG:4326`).
* **Tối ưu hóa sang Cloud Optimized GeoTIFF (COG):**
  * Bản chất GeoTIFF thông thường lưu trữ theo dòng kẻ liên tục (Scanline). Muốn xem một góc nhỏ phải giải nén toàn bộ ảnh.
  * Module [`src/cog/converter.py`](../src/cog/converter.py) ưu tiên chuyển đổi qua **`rio-cogeo`** (không phụ thuộc Docker), sau đó tự động dự phòng bằng **`gdal_translate` cục bộ** hoặc **Docker ODM**:
    ```bash
    gdal_translate odm_orthophoto.tif odm_orthophoto_cog.tif -of COG -co COMPRESS=DEFLATE
    ```
  * Tổ chức lại dữ liệu thành các khối ô vuông kích thước $256 \times 256$ pixels (Internal Tiling) kèm theo các tầng kim tự tháp ảnh thu nhỏ (Overview levels: 2, 4, 8, 16...).
  * Cho phép máy chủ đọc đúng vùng cần xem thông qua kỹ thuật **HTTP Range Request** mà không cần load toàn bộ file.

---

### Bước 3: Khởi tạo Dynamic Tile Server với TiTiler (Cell 9 – 11)
* **Kiến trúc Server:**
  * TiTiler được viết trên nền FastAPI và Rio-tiler.
  * Trong Notebook hoặc pipeline, server được khởi chạy trong một **Background Daemon Thread** (`threading.Thread`) gắn với tiến trình `uvicorn` trên cổng `8000`, giúp server chạy ngầm liên tục mà không làm đóng băng (block) việc thực thi các bước tiếp theo.
  * **Lưu ý khi chạy qua CLI `run-all`:** Vì daemon thread tự kết thúc khi lệnh CLI hoàn tất, để trình duyệt tải được lớp ảnh trực giao trong `webmap.html`, hãy chạy riêng lệnh `python main.py serve --port 8000` ở một terminal khác.
* **Cơ chế phục vụ Tile động (Dynamic Tiling):**
  * Khi client (Leaflet) yêu cầu một ô bản đồ tại tọa độ `{z}/{x}/{y}`, TiTiler tự động tính toán vùng không gian tương ứng, mở file COG qua HTTP/File range request, render thành ảnh PNG kích thước $256 \times 256$ và trả về ngay tức thì.
  * **Ưu điểm vượt trội:** Tiết kiệm 100% dung lượng ổ cứng so với phương pháp cắt gạch tĩnh cổ điển (`gdal2tiles.py` phải sinh hàng vạn file con ra ổ đĩa).

---

### Bước 4: Nhận diện đối tượng (YOLO) & Chuyển đổi tọa độ sang GeoJSON (Cell 12 – 14)
* **Thách thức:** Ảnh trực giao UAV có kích thước khổng lồ (hàng nghìn đến hàng vạn pixel). Nếu đưa thẳng vào YOLO, ảnh sẽ bị thu nhỏ về $640 \times 640$, làm các đối tượng nhỏ (người, ô tô, mái tôn, thuyền bè) bị biến mất.
* **Kỹ thuật Sliding Window (Cửa sổ trượt):**
  * Cấu hình mặc định: `window_size = 1024`, `stride = 800` → Độ chồng lấn (Overlap) **~21.9%**, `imgsz = 640`, `conf = 0.25`, `iou = 0.45` với trọng số mặc định `weights/dronevehicle_yolo11x_obb.pt`.
  * Hỗ trợ đồng thời cả mô hình **OBB (Oriented Bounding Box)** và **HBB (Horizontal Bounding Box)** như VisDrone YOLO26s, Argus YOLO11l hay YOLOv8 (có thể lọc lớp đối tượng qua `--classes`).
* **Rotated Polygon NMS (`nms_rotated_detections`):**
  * Kết hợp **AABB overlap guard** nhanh trước khi tính IoU đa giác chính xác bằng **Shapely** (`_polygon_iou`). Nhờ đó, các xe đỗ sát nhau theo phương chéo/song song (hộp bao ngang bị chồng lấn nhưng đa giác xoay không giao nhau) vẫn được bảo toàn thay vì bị loại nhầm.
* **Thuật toán chuyển đổi không gian (Pixel ➔ Map Coordinates) & Hướng trục OBB:**
  1. Với mỗi đa giác 4 góc cục bộ (hoặc HBB), cộng bù offset cửa sổ `[x_offset, y_offset]` để có tọa độ pixel toàn cục `[px, py]`.
  2. Nhân với ma trận **Affine Transform** của GeoTIFF để quy đổi ra tọa độ phẳng UTM mét:
     $$\begin{pmatrix} X_{proj} \\ Y_{proj} \end{pmatrix} = \begin{pmatrix} GT_0 & GT_1 & GT_2 \\ GT_3 & GT_4 & GT_5 \end{pmatrix} \begin{pmatrix} px \\ py \\ 1 \end{pmatrix}$$
  3. Tính góc hướng trục dọc (`compute_orientation_deg`) từ cạnh dài nhất của đa giác OBB trong hệ tọa độ chiếu phẳng, quy về góc phương vị `angle_deg ∈ [0°, 180°)` tính theo chiều kim đồng hồ từ hướng Bắc địa lý.
  4. Dùng `pyproj.Transformer` chiếu từ hệ tọa độ UTM sang **WGS84 EPSG:4326** $(Lon, Lat)$.
  5. Đóng gói thành định dạng chuẩn **GeoJSON** (`Polygon` kèm `is_obb`, `angle_deg`, `obb_corners_pixel`) và lưu ra file (mẫu tại [`sample_outputs/detections.geojson`](../sample_outputs/detections.geojson)).

---

### Bước 5: Trực quan hóa bản đồ WebGIS tương tác (Cell 15 – 18)
Hệ thống kết hợp đồng thời 3 lớp bản đồ theo thứ tự từ dưới lên trên:
1. **Lớp nền (Base Layer):** Bản đồ OpenStreetMap (OSM) toàn cầu.
2. **Lớp Raster (Overlay Layer):** Lớp ảnh trực giao UAV độ nét cao từ TiTiler thông qua URL:
   `http://127.0.0.1:8000/cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png?url=...`
3. **Lớp Vector (Overlay Layer):** Các đa giác OBB xoay / HBB màu đỏ từ file `detections.geojson`. Khi người dùng nhấp chuột vào đối tượng, popup sẽ hiển thị: Tên đối tượng, Mã ID, Độ tin cậy (%), **Hướng trục (OBB): `{angle_deg}°`** (nếu có), Vĩ độ (Lat) và Kinh độ (Lon).

Hệ thống cung cấp **2 phương thức hiển thị**:
* **Cách 5.1 (Folium):** Trực quan hóa bản đồ Python tương tác ngay trong cell output (tự động thêm trường `angle_deg` vào popup khi dữ liệu có OBB).
* **Cách 5.2 (Leaflet JS HTML thuần):** Tự động sinh file [`sample_outputs/webmap.html`](../sample_outputs/webmap.html) độc lập (HTML5 + CSS + Leaflet CDN) hiển thị đầy đủ đa giác OBB và hướng trục. File này có thể triển khai lên bất kỳ Web Server nào (Nginx, Apache, Vercel).

---

## 5. Bảng tổng hợp Ma trận dữ liệu (Data Flow Matrix)

| Bước | Module / Thư viện | Dữ liệu đầu vào (Input) | Dữ liệu đầu ra (Output) | Định dạng & Giao thức |
| :---: | :--- | :--- | :--- | :--- |
| **0** | `pip` / Python Runtime | Các gói thư viện | Môi trường sẵn sàng | Local Virtualenv |
| **1** | OpenDroneMap (ODM CLI) | `images/*.JPG` + `gcp_list.txt` | `odm_orthophoto.tif` | GeoTIFF (Scanline, CRS UTM) |
| **2** | `rio-cogeo` / GDAL / Rasterio | `odm_orthophoto.tif` | `odm_orthophoto_cog.tif` | Cloud Optimized GeoTIFF (Tiled 256/512, Overviews) |
| **3** | TiTiler / Uvicorn | `odm_orthophoto_cog.tif` | Dynamic Tile Stream | HTTP XYZ Tiles (`/z/x/y.png`) |
| **4** | YOLO11-OBB / HBB + Shapely + Rasterio + Pyproj | Lát cắt `1024×1024` (stride `800`, `imgsz 640`) từ COG | `detections.geojson` | GeoJSON (WGS84 Polygon + `is_obb`, `angle_deg`) |
| **5** | Leaflet JS / Folium | OSM + Tile URL + GeoJSON | Webmap hoàn chỉnh | HTML5 / CSS3 / JavaScript |

---

## 6. Kết luận & Điểm nổi bật của Kiến trúc
1. **Linh hoạt cả Modular CLI/API lẫn Notebook:** Vận hành khép kín từ trắc địa thô, Dynamic Tile Server, AI OBB inference đến giao diện WebGIS qua cả `src/` (`python main.py`) và Jupyter Notebook.
2. **Tiêu chuẩn công nghiệp:** Sử dụng COG + TiTiler là kiến trúc hiện đại nhất hiện nay cho các nền tảng viễn thám vệ tinh/drone cỡ lớn (tương tự kiến trúc của NASA, Sentinel Hub, Planet Labs).
3. **Giải quyết triệt để bài toán quy mô (Scale):** Kỹ thuật Sliding Window và Dynamic Tiling cho phép xử lý những file ảnh trực giao hàng chục Gigabyte mà không gây tràn RAM hay đứng máy.

# 🛰️ SƠ ĐỒ & BÁO CÁO LUỒNG HOẠT ĐỘNG TOÀN DIỆN CỦA NOTEBOOK
## Dự án: Xử lý ảnh viễn thám & WebGIS (WebODM ➔ GDAL/COG ➔ TiTiler ➔ YOLO ➔ Leaflet JS)
**File thực thi chính:** [`TH_WebODM_TiTiler_YOLO_WebMap.ipynb`](file:///mnt/external_ssd/XuLyAnh/TH_WebODM_TiTiler_YOLO_WebMap.ipynb)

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
    subgraph S2["Giai đoạn 2: Tối ưu hóa COG & Metadata (GDAL / Rasterio)"]
        C1["Đọc CRS, Transform, Bounds bằng rasterio"]
        C2["Chuyển đổi sang COG qua Docker ODM (gdal_translate)"]
        C3["Tạo cấu trúc Tiling 256x256 & Kim tự tháp Overviews"]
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
    subgraph S4["Giai đoạn 4: Nhận diện & Không gian hóa (YOLOv8 + Pyproj)"]
        E1["Cắt ô trượt Sliding Window (640x640, stride 500)"]
        E2["Inference bằng mô hình YOLOv8 (yolov8n.pt)"]
        E3["Lấy Bounding Box Pixel cục bộ (bx, by)"]
        E4["Biến đổi Affine: Pixel cục bộ -> Pixel toàn ảnh -> UTM"]
        E5["Chuyển đổi hệ tọa độ: UTM -> WGS84 Lat/Lon (EPSG:4326)"]
        E6[("File detections.geojson")]
        E1 --> E2 --> E3 --> E4 --> E5 --> E6
    end

    %% Khối WebGIS
    subgraph S5["Giai đoạn 5: Trực quan hóa WebGIS (Leaflet JS / Folium)"]
        F1["Lớp nền Base: OpenStreetMap (OSM)"]
        F2["Lớp Raster: Ảnh trực giao UAV từ TiTiler / Base64"]
        F3["Lớp Vector: Bounding Boxes từ detections.geojson"]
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
    actor User as Người dùng (Jupyter)
    participant Notebook as Jupyter Kernel (Python)
    participant ODM as OpenDroneMap (Docker)
    participant TiTiler as TiTiler Server (Port 8000)
    participant YOLO as YOLOv8 Engine
    participant Leaflet as Leaflet Webmap (Browser/Folium)

    Note over User,Notebook: Bước 0 & 1: Dựng ảnh trực giao
    User->>Notebook: Thực thi Cell kiểm tra ODM / Dữ liệu
    Notebook->>ODM: docker run opendronemap/odm (Images + gcp_list.txt)
    ODM-->>Notebook: Xuất file odm_orthophoto.tif (GeoTIFF)

    Note over User,Notebook: Bước 2: Chuẩn hóa COG
    Notebook->>Notebook: Đọc GeoTransform, CRS bằng rasterio
    Notebook->>ODM: gdal_translate -of COG (Tạo tile nội bộ & Overview)
    ODM-->>Notebook: Xuất odm_orthophoto_cog.tif

    Note over User,TiTiler: Bước 3: Phục vụ Tile động
    Notebook->>TiTiler: Khởi chạy uvicorn trong Background Daemon Thread
    Notebook->>TiTiler: GET /cog/tilejson.json?url=...
    TiTiler-->>Notebook: Trả về Metadata, Bounds, Tile URL Template

    Note over User,YOLO: Bước 4: Nhận diện & Đổi tọa độ
    Notebook->>YOLO: Tải mô hình YOLOv8n
    loop Mỗi cửa sổ Sliding Window (640x640)
        Notebook->>Notebook: Cắt tile từ COG (Overlap 22%)
        Notebook->>YOLO: predict(tile_img)
        YOLO-->>Notebook: Trả về Pixel Boxes [bx1, by1, bx2, by2]
        Notebook->>Notebook: Affine Transform: Pixel -> UTM -> WGS84
    end
    Notebook->>Notebook: Ghi file detections.geojson

    Note over User,Leaflet: Bước 5: Chiếu Webmap đa tầng
    Notebook->>Leaflet: Khởi tạo Map(center_lat, center_lon)
    Leaflet->>Leaflet: Tải Base Layer: OpenStreetMap
    Leaflet->>TiTiler: Yêu cầu Tile ảnh theo mức zoom: /{z}/{x}/{y}.png
    TiTiler-->>Leaflet: Trả về ảnh phân mảnh 256x256 (từ COG)
    Leaflet->>Notebook: Nạp detections.geojson (Hiển thị Bounding Box đỏ)
    Leaflet-->>User: Bản đồ tương tác hoàn chỉnh (Zoom/Pan/Popup)
```

---

## 3. Sơ đồ chi tiết 3 luồng xử lý trọng tâm

### 3.1. Luồng chuyển đổi và tối ưu hóa COG (Cloud Optimized GeoTIFF)
Khác với GeoTIFF truyền thống yêu cầu tải toàn bộ file về máy, COG cho phép máy chủ chỉ đọc đúng phần byte cần thiết qua HTTP GET Range Requests:

```mermaid
flowchart LR
    InGeoTIFF["GeoTIFF thường<br>(odm_orthophoto.tif)"] --> DockerGDAL["Docker ODM Container<br>(gdal_translate -of COG -co COMPRESS=DEFLATE)"]
    DockerGDAL --> Tile256["Cắt khối ô (Tiling Block: 256x256)"]
    DockerGDAL --> Overviews["Tạo tháp ảnh đa tỷ lệ (Decimation: 2, 4, 8, 16...)"]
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
    actor Notebook as Jupyter Notebook
    participant Raster as Rasterio (COG)
    participant YOLO as YOLOv8 Engine
    participant Affine as Ma trận Affine Transform
    participant Pyproj as Pyproj Transformer (EPSG:4326)
    participant GeoJSON as detections.geojson

    Notebook->>Raster: Quét cửa sổ Window(x_offset, y_offset, 640, 640)
    Raster-->>Notebook: Trả về ma trận ảnh tile_rgb (bước trượt step=500, chồng lấn ~22%)
    Notebook->>YOLO: Dự đoán vật thể (conf >= 0.20)
    YOLO-->>Notebook: Trả về BBox cục bộ: [bx1, by1, bx2, by2]
    Notebook->>Affine: Tọa độ toàn cục = [x_offset + bx, y_offset + by] * Transform
    Affine-->>Notebook: Tọa độ phẳng thực tế (Projected CRS, ví dụ: UTM Zone)
    Notebook->>Pyproj: Transform(X_proj, Y_proj)
    Pyproj-->>Notebook: Tọa độ địa lý chuẩn [Longitude, Latitude]
    Notebook->>GeoJSON: Đóng gói Feature (Polygon BBox + Class + Confidence)
```

---

### 3.3. Luồng kiến trúc xếp lớp WebGIS (Layer Stacking)
Bản đồ tương tác được xây dựng theo kiến trúc xếp chồng 3 tầng dữ liệu đồng bộ hệ quy chiếu:

```text
┌────────────────────────────────────────────────────────────────────────┐
│ [Lớp 3 - Vector Top Layer]                                             │
│ Bounding Boxes màu đỏ (#ff1744) kèm Tooltip & Popup thông số           │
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
  * `rasterio` & `pyproj`: Đọc thông tin ma trận Affine, hệ quy chiếu địa lý (CRS) và chuyển đổi hệ tọa độ không gian.
  * `titiler.core`, `titiler.application`, `uvicorn`: Cung cấp dịch vụ Tile Server động chuẩn OGC/Slippy Map.
  * `ultralytics`: Mô hình thị giác máy tính YOLOv8.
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
  * Lệnh chuyển đổi:
    ```bash
    gdal_translate odm_orthophoto.tif odm_orthophoto_cog.tif -of COG -co COMPRESS=DEFLATE
    ```
  * Tổ chức lại dữ liệu thành các khối ô vuông kích thước $256 \times 256$ pixels (Internal Tiling) kèm theo các tầng kim tự tháp ảnh thu nhỏ (Overview levels: 2, 4, 8, 16...).
  * Cho phép máy chủ đọc đúng vùng cần xem thông qua kỹ thuật **HTTP Range Request** mà không cần load toàn bộ file.

---

### Bước 3: Khởi tạo Dynamic Tile Server với TiTiler (Cell 9 – 11)
* **Kiến trúc Server:**
  * TiTiler được viết trên nền FastAPI và Rio-tiler.
  * Trong Notebook, server được khởi chạy trong một **Background Daemon Thread** (`threading.Thread`) gắn với tiến trình `uvicorn` trên cổng `8000`, giúp server chạy ngầm liên tục mà không làm đóng băng (block) việc thực thi các cell tiếp theo.
* **Cơ chế phục vụ Tile động (Dynamic Tiling):**
  * Khi client (Leaflet) yêu cầu một ô bản đồ tại tọa độ `{z}/{x}/{y}`, TiTiler tự động tính toán vùng không gian tương ứng, mở file COG qua HTTP/File range request, render thành ảnh PNG kích thước $256 \times 256$ và trả về ngay tức thì.
  * **Ưu điểm vượt trội:** Tiết kiệm 100% dung lượng ổ cứng so với phương pháp cắt gạch tĩnh cổ điển (`gdal2tiles.py` phải sinh hàng vạn file con ra ổ đĩa).

---

### Bước 4: Nhận diện đối tượng (YOLO) & Chuyển đổi tọa độ sang GeoJSON (Cell 12 – 14)
* **Thách thức:** Ảnh trực giao UAV có kích thước khổng lồ (hàng nghìn đến hàng vạn pixel). Nếu đưa thẳng vào YOLO, ảnh sẽ bị thu nhỏ về $640 \times 640$, làm các đối tượng nhỏ (người, ô tô, mái tôn, thuyền bè) bị biến mất.
* **Kỹ thuật Sliding Window (Cửa sổ trượt):**
  * Kích thước cửa sổ: $640 \times 640$ pixels.
  * Bước trượt (Step/Stride): $500$ pixels $\rightarrow$ Độ chồng lấn (Overlap) đạt **22%**, đảm bảo các đối tượng nằm ở ranh giới giữa 2 ô cắt không bị cắt đứt.
* **Thuật toán chuyển đổi không gian (Pixel ➔ Map Coordinates):**
  1. Với mỗi box $[bx_1, by_1, bx_2, by_2]$ trong tile cục bộ, cộng bù offset để có tọa độ pixel toàn cục trên ảnh lớn $[gx, gy]$.
  2. Nhân với ma trận **Affine Transform** của GeoTIFF để quy đổi ra tọa độ phẳng UTM mét:
     $$\begin{pmatrix} X_{proj} \\ Y_{proj} \end{pmatrix} = \begin{pmatrix} GT_0 & GT_1 & GT_2 \\ GT_3 & GT_4 & GT_5 \end{pmatrix} \begin{pmatrix} gx \\ gy \\ 1 \end{pmatrix}$$
  3. Dùng `pyproj.Transformer` chiếu từ hệ tọa độ UTM sang hệ tọa độ địa lý quốc tế **WGS84 EPSG:4326** $(Lon, Lat)$.
  4. Đóng gói thành định dạng chuẩn **GeoJSON** (`Polygon` đại diện cho 4 góc bounding box trên mặt đất) và lưu ra file [`detections.geojson`](file:///mnt/external_ssd/XuLyAnh/detections.geojson).

---

### Bước 5: Trực quan hóa bản đồ WebGIS tương tác (Cell 15 – 18)
Hệ thống kết hợp đồng thời 3 lớp bản đồ theo thứ tự từ dưới lên trên:
1. **Lớp nền (Base Layer):** Bản đồ OpenStreetMap (OSM) toàn cầu.
2. **Lớp Raster (Overlay Layer):** Lớp ảnh trực giao UAV độ nét cao từ TiTiler thông qua URL:
   `http://127.0.0.1:8000/cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png?url=...`
3. **Lớp Vector (Overlay Layer):** Các Bounding Boxes màu đỏ từ file `detections.geojson`. Khi người dùng nhấp chuột vào hộp, popup sẽ hiển thị: Tên đối tượng, Độ tin cậy (%), Vĩ độ (Lat) và Kinh độ (Lon).

Notebook cung cấp **2 phương thức hiển thị**:
* **Cách 5.1 (Folium):** Trực quan hóa bản đồ Python tương tác ngay trong cell output.
* **Cách 5.2 (Leaflet JS HTML thuần):** Tự động sinh file [`webmap.html`](file:///mnt/external_ssd/XuLyAnh/webmap.html) độc lập (HTML5 + CSS + Leaflet CDN) và nhúng kiểm tra trực tiếp qua `IPython.display.IFrame`. File này có thể triển khai lên bất kỳ Web Server nào (Nginx, Apache, Vercel).

---

## 5. Bảng tổng hợp Ma trận dữ liệu (Data Flow Matrix)

| Bước | Module / Thư viện | Dữ liệu đầu vào (Input) | Dữ liệu đầu ra (Output) | Định dạng & Giao thức |
| :---: | :--- | :--- | :--- | :--- |
| **0** | `pip` / Python Runtime | Các gói thư viện | Môi trường sẵn sàng | Local Virtualenv |
| **1** | OpenDroneMap (ODM CLI) | `images/*.JPG` + `gcp_list.txt` | `odm_orthophoto.tif` | GeoTIFF (Scanline, CRS UTM) |
| **2** | GDAL / Rasterio | `odm_orthophoto.tif` | `odm_orthophoto_cog.tif` | Cloud Optimized GeoTIFF (Tiled 256, Overviews) |
| **3** | TiTiler / Uvicorn | `odm_orthophoto_cog.tif` | Dynamic Tile Stream | HTTP XYZ Tiles (`/z/x/y.png`) |
| **4** | YOLOv8 + Rasterio + Pyproj | Lát cắt $640\times 640$ từ COG | `detections.geojson` | GeoJSON (WGS84 EPSG:4326 Polygon) |
| **5** | Leaflet JS / Folium | OSM + Tile URL + GeoJSON | Webmap hoàn chỉnh | HTML5 / CSS3 / JavaScript |

---

## 6. Kết luận & Điểm nổi bật của Kiến trúc
1. **Khép kín 100% trong Notebook:** Từ khâu xử lý trắc địa thô, chạy máy chủ tile ngầm, chạy AI inference đến giao diện web hoàn chỉnh mà không cần rời khỏi môi trường Jupyter.
2. **Tiêu chuẩn công nghiệp:** Sử dụng COG + TiTiler là kiến trúc hiện đại nhất hiện nay cho các nền tảng viễn thám vệ tinh/drone cỡ lớn (tương tự kiến trúc của NASA, Sentinel Hub, Planet Labs).
3. **Giải quyết triệt để bài toán quy mô (Scale):** Kỹ thuật Sliding Window và Dynamic Tiling cho phép xử lý những file ảnh trực giao hàng chục Gigabyte mà không gây tràn RAM hay đứng máy.

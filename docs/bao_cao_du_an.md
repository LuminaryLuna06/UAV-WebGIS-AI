# BÁO CÁO ĐỒ ÁN / CHUYÊN ĐỀ KỸ THUẬT

## Đề tài: Xây dựng hệ thống xử lý ảnh UAV, chuẩn hóa COG, phục vụ bản đồ động và nhận diện đối tượng bằng AI trên nền tảng WebGIS (`UAV-WebGIS-AI`)

* **Dự án:** `UAV-WebGIS-AI` — Industrial Geospatial AI & WebGIS Pipeline
* **Luồng công nghệ:** OpenDroneMap (WebODM / ODM CLI) $\rightarrow$ GDAL / COG $\rightarrow$ TiTiler $\rightarrow$ YOLOv8 $\rightarrow$ Leaflet JS / Folium
* **Tài liệu thực thi trọng tâm:** `notebooks/TH_WebODM_TiTiler_YOLO_WebMap.ipynb`

---

## MỤC LỤC

1. [Chương 1. Tổng quan & Đặt vấn đề](#chương-1-tổng-quan--đặt-vấn-đề)
2. [Chương 2. Cơ sở lý thuyết & Công nghệ sử dụng](#chương-2-cơ-sở-lý-thuyết--công-nghệ-sử-dụng)
3. [Chương 3. Triển khai quy trình thực nghiệm trên Jupyter Notebook & Hướng dẫn sử dụng công cụ](#chương-3-triển-khai-quy-trình-thực-nghiệm-trên-jupyter-notebook--hướng-dẫn-sử-dụng-công-cụ)
4. [Chương 4. Thực nghiệm, Kiểm thử & Đánh giá kết quả](#chương-4-thực-nghiệm-kiểm-thử--đánh-giá-kết-quả)
5. [Chương 5. Kết luận & Hướng phát triển](#chương-5-kết-luận--hướng-phát-triển)

---

## Chương 1. Tổng quan & Đặt vấn đề

### 1.1. Bối cảnh và nhu cầu thực tế
Sự phát triển mạnh mẽ của thiết bị bay không người lái (UAV / Drone) giúp việc thu thập ảnh viễn thám độ phân giải siêu cao (Ground Sample Distance – GSD đạt mức vài cm/pixel) trở nên nhanh chóng và tiết kiệm chi phí. Ảnh trực giao (Orthophoto) dựng từ UAV được ứng dụng rộng rãi trong quản lý đô thị, giám sát giao thông, khảo sát hạ tầng, nông nghiệp chính xác và quan trắc tài nguyên.

Tuy nhiên, để đưa dữ liệu từ những bức ảnh chụp rời rạc của drone thành một sản phẩm bản đồ web thông minh có khả năng nhận diện đối tượng tự động bằng AI, hệ thống phải vượt qua 3 nút thắt kỹ thuật lớn:

1. **Kích thước ảnh trực giao quá lớn (Gigapixel):** Một file GeoTIFF sau ghép ảnh có dung lượng từ hàng trăm MB đến hàng GB. Trình duyệt web không thể tải trực tiếp toàn bộ file này về bộ nhớ để hiển thị.
2. **Mất chi tiết đối tượng nhỏ khi đưa vào mô hình AI:** Các mạng phát hiện đối tượng như YOLOv8 thường co ảnh đầu vào về kích thước chuẩn $640 \times 640$ pixel. Nếu ép cả bức ảnh trực giao rộng hàng chục nghìn pixel vào $640 \times 640$, các vật thể nhỏ như xe hơi, người đi bộ, dù bãi biển sẽ bị thu nhỏ thành vài pixel và biến mất.
3. **Khoảng cách giữa tọa độ Pixel và tọa độ Địa lý:** Kết quả từ mô hình thị giác máy tính chỉ dừng ở tọa độ pixel cục bộ $[x_1, y_1, x_2, y_2]$, chưa thể định vị chính xác trên bản đồ số toàn cầu nếu không qua bước chuyển đổi hệ quy chiếu.

### 1.2. Mục tiêu đề tài
Xây dựng một quy trình khép kín (**End-to-End Pipeline**) giải quyết triệt để 3 bài toán trên thông qua chuỗi công nghệ hiện đại:
* Ghép ảnh trực giao UAV có độ chính xác hình học cao bằng **OpenDroneMap (ODM)** (hỗ trợ điểm khống chế mặt đất GCP).
* Chuẩn hóa dữ liệu sang định dạng **Cloud Optimized GeoTIFF (COG)** phục vụ truy xuất đám mây.
* Triển khai máy chủ bản đồ động **TiTiler** render tile XYZ theo thời gian thực qua **HTTP Range Requests**.
* Áp dụng kỹ thuật **Sliding Window** với **YOLOv8** kết hợp biến đổi **Affine + Pyproj** để không gian hóa kết quả AI ra **GeoJSON (`EPSG:4326`)**.
* Trực quan hóa đa lớp trên **Folium** và **Leaflet JS** độc lập, đồng thời cung cấp bộ công cụ dòng lệnh (CLI) và script tự động đi kèm.

---

## Chương 2. Cơ sở lý thuyết & Công nghệ sử dụng

### 2.1. Trắc địa ảnh UAV (Photogrammetry) & Điểm khống chế mặt đất (GCP)
* **Structure from Motion (SfM):** Thuật toán trích xuất đặc trưng tương đồng giữa các ảnh UAV chụp chồng phủ (overlap 70–80%) để tái tạo đám mây điểm 3D và ước lượng vị trí, góc xoay camera.
* **Direct Georeferencing vs GCP + Bundle Adjustment:**
  * Định vị trực tiếp chỉ dựa vào GPS EXIF trên drone dân dụng thường có sai số $1\text{ – }3\text{ m}$ (hoặc $2\text{ – }5\text{ m}$) và dễ gặp hiện tượng uốn cong mô hình (*Doming Effect*) do sai số ước lượng tiêu cự camera.
  * Khi đưa file điểm khống chế mặt đất `gcp_list.txt` (đo bằng GNSS RTK độ chính xác centimet) vào ngay bước **Bundle Adjustment**, ODM tối ưu hóa đồng thời tọa độ 3D và tham số nội/ngoại camera, triệt tiêu hiệu ứng cong lòng chảo.

### 2.2. Chuẩn Cloud Optimized GeoTIFF (COG) và HTTP Range Request
Khác với GeoTIFF thông thường lưu trữ tuần tự theo dòng quét (*Scanline*), COG tổ chức cấu trúc nội bộ gồm hai thành phần then chốt:
1. **Internal Tiling:** Chia dữ liệu ảnh thành các khối ô vuông $256 \times 256$ (hoặc $512 \times 512$) pixel.
2. **Pyramid Overviews:** Nhúng sẵn các tầng ảnh thu nhỏ theo hệ số giảm mẫu ($2, 4, 8, 16\dots$).

Nhờ có bảng chỉ mục (Header Index) và cấu trúc lát gạch, máy chủ chỉ cần gửi **HTTP `Range` Request** để đọc đúng vài chục KB dữ liệu cần thiết tại vùng người dùng đang xem thay vì tải cả file lớn.

| Tiêu chí | GeoTIFF truyền thống (Scanline) | Cloud Optimized GeoTIFF (COG) |
| :--- | :--- | :--- |
| **Cấu trúc lưu trữ** | Dải quét ngang liên tục | Khối vuông $256\times 256$ + Overviews đa tỷ lệ |
| **Truy xuất qua Web** | Phải tải toàn bộ file về xử lý | Chỉ đọc đúng vùng byte cần thiết qua Range Request |
| **Lưu trữ Cloud (S3/GCS)** | Kém hiệu quả | Chuẩn Cloud-Native tối ưu |

### 2.3. Hệ quy chiếu tọa độ & Phép biến đổi không gian
* **UTM (Universal Transverse Mercator):** Hệ tọa độ phẳng chiếu hình trụ ngang, đơn vị **mét** (Easting, Northing). Ma trận `GeoTransform` của ảnh trực giao thường gắn với hệ UTM để mỗi pixel có kích thước mặt đất đồng đều ($dx, dy$).
* **WGS84 (`EPSG:4326`):** Hệ tọa độ trắc địa toàn cầu, đơn vị **độ thập phân** (Kinh độ `Longitude`, Vĩ độ `Latitude`) — chuẩn bắt buộc của **GeoJSON** (RFC 7946).
* **Web Mercator (`EPSG:3857`):** Hệ quy chiếu chuẩn cho lưới Slippy Map (`WebMercatorQuad`) của OpenStreetMap, Leaflet và TiTiler.

**Công thức biến đổi Affine 6 tham số (`GeoTransform`):**
Với pixel toàn cục $(gx, gy)$ và ma trận $GT = [GT_0, GT_1, GT_2, GT_3, GT_4, GT_5]$:
$$X_{proj} = GT_0 + gx \cdot GT_1 + gy \cdot GT_2$$
$$Y_{proj} = GT_3 + gx \cdot GT_4 + gy \cdot GT_5$$
Sau đó, tọa độ phẳng $(X_{proj}, Y_{proj})$ được chiếu ngược sang WGS84 $(\lambda, \varphi)$ thông qua `pyproj.Transformer.from_crs(src_crs, "EPSG:4326", always_xy=True)`.

### 2.4. Máy chủ bản đồ động TiTiler & WebGIS
| Tiêu chí | Chia lưới tĩnh (`gdal2tiles.py`) | Máy chủ Tile động (`TiTiler`) |
| :--- | :--- | :--- |
| **Cơ chế** | Cắt trước toàn bộ thành hàng vạn file PNG | Đọc COG và render PNG $256\times 256$ trong RAM khi có request |
| **Dung lượng đĩa** | Tăng gấp 1.5 – 3 lần file gốc | Không phát sinh file tile tĩnh |
| **Cập nhật dữ liệu** | Phải cắt lại từ đầu | Tức thì qua tham số `?url=...` |

### 2.5. YOLOv8 kết hợp Sliding Window & Spatial NMS
* **Sliding Window:** Chia ảnh lớn thành các cửa sổ vuông kích thước $W \times W = 640 \times 640$ với bước trượt $S = 500$ pixel.
  $$\text{Overlap Ratio} = \frac{W - S}{W} = \frac{640 - 500}{640} \approx 21.875\%$$
  Vùng chồng lấn $140$ pixel giúp các vật thể nằm ở biên ô cắt vẫn xuất hiện trọn vẹn ở ô liền kề.
* **Spatial NMS (Non-Maximum Suppression):** Khi áp dụng cho quy trình mở rộng/hậu kỳ, các bounding box sau khi quy đổi về hệ pixel toàn cục được lọc trùng bằng chỉ số $IoU = \frac{\text{Area}_{\text{inter}}}{\text{Area}_{\text{union}}}$ với ngưỡng `IoU = 0.45` để giữ lại box có độ tin cậy cao nhất.

---

## Chương 3. Triển khai quy trình thực nghiệm trên Jupyter Notebook & Hướng dẫn sử dụng công cụ

Chương này trình bày chi tiết luồng xử lý thực nghiệm từng bước trên file notebook chính **`notebooks/TH_WebODM_TiTiler_YOLO_WebMap.ipynb`** (gồm 20 cells, chia thành 6 bước từ Bước 0 đến Bước 6), đồng thời tổng hợp cách vận hành đầy đủ các công cụ đi kèm trong dự án.

### 3.1. Luồng xử lý tổng thể trong Notebook

```mermaid
flowchart TD
    B0["Bước 0 (Cell 1-2): Nạp thư viện & cấu hình sys.path"] --> B1["Bước 1 (Cell 3-4): Chọn dataset, kiểm tra GCP & odm_orthophoto.tif"]
    B1 --> B2["Bước 2 (Cell 5-8): Đọc Metadata Rasterio & chuyển đổi COG qua Docker GDAL"]
    B2 --> B3["Bước 3 (Cell 9-11): Chạy TiTiler Server nền (Daemon Thread) & test TileJSON"]
    B3 --> B4["Bước 4 (Cell 12-14): YOLOv8 Sliding Window (640x640, step 500) -> detections.geojson"]
    B4 --> B5A["Bước 5.1 (Cell 16): Bản đồ Folium nhúng ImageOverlay Base64 + GeoJSON"]
    B4 --> B5B["Bước 5.2 (Cell 18): Xuất webmap.html (Leaflet JS + TiTiler XYZ + GeoJSON)"]
```

### 3.2. Phân tích chi tiết từng bước trong `TH_WebODM_TiTiler_YOLO_WebMap.ipynb`

#### Bước 0 — Chuẩn bị môi trường & thư viện (Cell 1–2)
* **Mục đích:** Khởi tạo các thư viện xử lý hệ thống, tính toán mảng, đọc ảnh và đường dẫn workspace.
* **Cài đặt trong Cell 2:** Import `os`, `sys`, `json`, `math`, `time`, `subprocess`, `threading`, `numpy`, `cv2`, `matplotlib.pyplot`, `PIL.Image`. Tự động phát hiện nếu Notebook đang chạy từ thư mục `notebooks/` để thêm thư mục gốc repository (`repo_root`) vào `sys.path`.

#### Bước 1 — Cấu hình dữ liệu & Kiểm tra đầu vào OpenDroneMap (Cell 3–4)
* **Mục đích:** Định danh bộ dữ liệu UAV, kiểm tra điểm khống chế mặt đất (`gcp_list.txt`) và kiểm tra xem file ảnh trực giao (`odm_orthophoto/odm_orthophoto.tif`) đã tồn tại hay chưa.
* **Các bộ dữ liệu hỗ trợ khai báo trong Cell 4:**
  1. `drone_dataset_brighton_beach-master` (18 ảnh drone — chạy thử nghiệm nhanh).
  2. `Aerial234` (mặc định `DATASET_NAME = "Aerial234"` — bộ ảnh UAV khuôn viên đại học).
  3. `odm_data_copr` (41 ảnh drone kèm file GCP thực địa WGS84 UTM Zone 11).
* **Xử lý:** Nếu có `gcp_list.txt`, notebook đọc dòng đầu tiên để in thông tin hệ quy chiếu (CRS) và đếm số điểm quan trắc. Nếu chưa có `odm_orthophoto.tif`, cell gợi ý câu lệnh chạy Docker ODM (`odm <DATASET_DIR> --end-with odm_orthophoto --cog --dsm`).

#### Bước 2 — Trích xuất Metadata tọa độ & Chuẩn hóa sang COG (Cell 5–8)
* **Cell 6 (Đọc Metadata địa lý):** Mở `ORTHO_ORIGINAL` bằng `rasterio.open(...)` để trích xuất:
  * Kích thước ảnh (`src.height x src.width`), số kênh màu (`src.count`), độ phân giải pixel (`src.res`), hệ quy chiếu (`src.crs`), `src.bounds` và ma trận `src.transform`.
  * Dùng `pyproj.Transformer.from_crs(src.crs, "EPSG:4326", always_xy=True)` để quy đổi 4 góc ảnh sang Kinh độ / Vĩ độ (`WGS84`).
* **Cell 8 (Chuyển đổi & Xác thực COG):**
  * Nếu chưa có `odm_orthophoto_cog.tif`, notebook gọi `subprocess.run(...)` chạy container `opendronemap/odm:latest` với `--entrypoint /code/SuperBuild/install/bin/gdal_translate` và tùy chọn `-of COG -co COMPRESS=DEFLATE`. Cách làm này giúp notebook chạy độc lập mà không bắt buộc máy host phải cài sẵn GDAL CLI.
  * Sau khi tạo xong, notebook mở lại file COG bằng `rasterio` để xác thực `cog.block_shapes[0]` (khối lát gạch), `cog.overviews(i)` (các tầng kim tự tháp thu nhỏ) và `cog.driver`.

#### Bước 3 — Khởi tạo TiTiler Dynamic Tile Server trên Background Thread (Cell 9–11)
* **Cell 10 (Chạy Server không block Notebook):**
  * Import `titiler.application.main.app` và cấu hình `uvicorn.Config(titiler_app, host="127.0.0.1", port=8000, log_level="warning")`.
  * Kiểm tra cổng `8000` bằng `socket.connect_ex`; nếu chưa có tiến trình lắng nghe thì khởi chạy `uvicorn` trong một `threading.Thread(target=start_titiler, daemon=True)`. Cơ chế daemon thread đảm bảo các cell phía sau tiếp tục chạy bình thường trong khi server tile luôn sẵn sàng phục vụ.
* **Cell 11 (Kiểm tra Health & TileJSON):** Gửi HTTP `GET` tới endpoint `/cog/WebMercatorQuad/tilejson.json?url=<abs_cog_path>` để kiểm tra kết nối và lấy `tiles[0]` (Tile URL Template), `minzoom`/`maxzoom`, `bounds`.

#### Bước 4 — Nhận diện đối tượng YOLOv8 Sliding Window & Xuất GeoJSON (Cell 12–14)
* **Cell 13:** Tải trọng số pre-trained `YOLO("yolov8n.pt")`.
* **Cell 14 (Lõi thuật toán GeoAI trong Notebook):**
  1. Mở file `COG_OUTPUT` bằng `rasterio`, đọc `transform`, `crs`, `img_height`, `img_width` và tạo `Transformer.from_crs(crs, "EPSG:4326", always_xy=True)`.
  2. Duyệt ảnh theo hai vòng lặp `y_offset`, `x_offset` với `tile_size = 640`, `step = 500` (chồng lấn $140\text{ px} \approx 22\%$).
  3. Bỏ qua các ô mép quá nhỏ (`w < 100` hoặc `h < 100`) và các vùng nền đen/NoData (`np.mean(tile_img) < 10`) để tiết kiệm thời gian suy luận.
  4. Cắt từng cửa sổ qua `rasterio.windows.Window(x_offset, y_offset, w, h)`, chuyển thứ tự trục từ `(C, H, W)` sang `(H, W, C)` và chạy `model.predict(tile_img, conf=0.20, verbose=False)`.
  5. Với mỗi bounding box cục bộ `(bx1, by1, bx2, by2)`:
     * Cộng offset để ra tọa độ pixel toàn cục: `gx1 = x_offset + bx1`, `gy1 = y_offset + by1`, `gx2 = x_offset + bx2`, `gy2 = y_offset + by2`.
     * Tạo polygon 5 đỉnh khép kín `[(gx1, gy1), (gx2, gy1), (gx2, gy2), (gx1, gy2), (gx1, gy1)]`.
     * Áp dụng `transform * (px, py)` để chuyển sang tọa độ phẳng bản đồ (Projected CRS), rồi `transformer.transform(X, Y)` sang `[Lon, Lat]` chuẩn `EPSG:4326`.
  6. Đóng gói toàn bộ thành `FeatureCollection` (mỗi `Feature` chứa `id`, `class`, `confidence` %, `center_lon`, `center_lat`) và lưu ra file `detections.geojson`.

#### Bước 5 — Trực quan hóa tương tác trên WebGIS (Cell 15–18)
Notebook cài đặt song song **2 phương án hiển thị** phục vụ hai ngữ cảnh sử dụng khác nhau:

1. **Cách 5.1 — Hiển thị trực tiếp trong Notebook bằng Folium (Cell 16):**
   * Lấy `bounds` từ `COG_OUTPUT` quy đổi sang WGS84 và tính tâm bản đồ `(c_lat, c_lon)`.
   * Đọc bản xem trước độ phân giải tối đa $1200\text{ px}$ (`out_shape`), mã hóa **PNG Base64** nhúng qua `folium.raster_layers.ImageOverlay`. Cách thiết kế này giải quyết triệt để lỗi *Mixed Content* hoặc chặn cổng cục bộ `8000` khi người dùng mở Jupyter qua HTTPS / Cloudflare Tunnel trên trình duyệt.
   * Chồng thêm lớp nền **OpenStreetMap** (`max_zoom=24`, `max_native_zoom=19`), lớp vector `folium.GeoJson` từ `detections.geojson` (có tooltip/popup), `m.fit_bounds(...)` và `folium.LayerControl`.
2. **Cách 5.2 — Xuất file HTML Leaflet JS độc lập (Cell 18):**
   * Sinh file `webmap.html` hoàn chỉnh (HTML5 + CSS + Leaflet `1.9.4`) và nhúng xem trước bằng `IPython.display.IFrame`.
   * Phiên bản này kết nối trực tiếp lớp ảnh trực giao tới **TiTiler Dynamic Tile URL** (`http://127.0.0.1:8000/cog/tiles/WebMercatorQuad/{z}/{x}/{y}.png?url=...`), giúp người dùng phóng to tới mức zoom 24 với độ nét gốc mà không làm nặng file HTML.
   * Kết hợp `info-panel` thống kê số vật thể, lớp `L.geoJSON` màu đỏ `#ff1744` kèm Popup chi tiết và `L.control.layers` bật/tắt 3 lớp bản đồ.

#### Bước 6 — Tổng kết & Thảo luận (Cell 19)
Tóm tắt bảng 6 thành phần kiến trúc và 3 câu hỏi ôn tập trọng tâm về GCP/Bundle Adjustment, Dynamic vs Static Tiling, và Sliding Window.

---

### 3.3. Hướng dẫn sử dụng các công cụ (Tools) trong dự án

Ngoài quy trình tương tác từng cell trong Notebook, dự án cung cấp đầy đủ các công cụ dòng lệnh và script để tự động hóa từ đầu đến cuối.

#### 1. Kích hoạt môi trường ảo Python (Venv)
Trong không gian làm việc hiện tại, các thư viện đã được cài đặt sẵn trong môi trường ảo ở thư mục cha (Python `3.14.4`):
```bash
cd /mnt/external_ssd/XuLyAnh/UAV-WebGIS-AI
source ../.venv/bin/activate
```
*(Nếu cài mới trên máy khác theo `README.md`: chạy `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`.)*

#### 2. Chạy Jupyter Notebook thực hành
```bash
jupyter notebook notebooks/TH_WebODM_TiTiler_YOLO_WebMap.ipynb
```
> **Lưu ý chọn Kernel:** Khi mở trên Jupyter/VS Code, cần trỏ kernel về `/mnt/external_ssd/XuLyAnh/.venv/bin/python` (nơi đã cài sẵn `rasterio`, `titiler`, `ultralytics`, `folium`, `pyproj`).

#### 3. Sử dụng Script ghép ảnh trực giao OpenDroneMap (`scripts/odm.sh`)
Script hỗ trợ chạy nhanh Docker `opendronemap/odm:latest` từ dòng lệnh, tự động gom ảnh vào thư mục `images/` nếu ảnh nằm ở gốc thư mục dự án:
```bash
# Xem hướng dẫn sử dụng script
./scripts/odm.sh --help

# Ghép ảnh trực giao cơ bản
./scripts/odm.sh /duong/dan/Aerial234

# Ghép ảnh với độ phân giải 2 cm/pixel, xuất kèm DSM và tối ưu COG
./scripts/odm.sh /duong/dan/Aerial234 --orthophoto-resolution 2 --dsm --cog
```
*Yêu cầu hệ thống:* Máy đã cài **Docker** và có quyền chạy Docker container.

#### 4. Sử dụng công cụ CLI tổng hợp (`main.py` / `uav-pipeline`)
Điểm khởi chạy `main.py` (xây dựng bằng `Click` trong `src/cli.py`, hoặc dùng lệnh `uav-pipeline` sau khi chạy `pip install -e .`) cung cấp 6 lệnh con:

```bash
# Xem danh sách lệnh và phiên bản
python main.py --help
python main.py --version

# 1. Kiểm tra bộ dữ liệu ảnh UAV, file GCP và trạng thái file TIFF/COG
python main.py odm-check Aerial234

# 2. Chuyển đổi GeoTIFF thường sang COG & tự động kiểm tra Block Size / Overviews
python main.py cog-convert Aerial234/odm_orthophoto/odm_orthophoto.tif \
    -o Aerial234/odm_orthophoto/odm_orthophoto_cog.tif --blocksize 256 --compression DEFLATE

# 3. Khởi chạy độc lập TiTiler Dynamic Tile Server
python main.py serve --host 127.0.0.1 --port 8000

# 4. Chạy YOLOv8 Sliding Window (kèm Spatial NMS) và xuất GeoJSON
python main.py detect Aerial234/odm_orthophoto/odm_orthophoto_cog.tif \
    --model yolov8n.pt --window-size 640 --stride 500 --conf 0.25 -o detections.geojson

# 5. Xuất file bản đồ WebMap HTML độc lập (Leaflet JS)
python main.py webmap Aerial234/odm_orthophoto/odm_orthophoto_cog.tif \
    --geojson detections.geojson --port 8000 -o webmap.html

# 6. Chạy tự động TOÀN BỘ pipeline chỉ với 1 lệnh (thêm --run-odm nếu chưa có orthophoto)
python main.py run-all --dataset Aerial234 --model yolov8n.pt --port 8000
```

#### 5. Chạy bộ kiểm thử đơn vị (Unit Tests)
```bash
python -m unittest discover -s tests -v
```

---

## Chương 4. Thực nghiệm, Kiểm thử & Đánh giá kết quả

### 4.1. Môi trường thực nghiệm
* **Hệ điều hành & Runtime:** Linux, Python `3.14.4` (venv `/mnt/external_ssd/XuLyAnh/.venv`).
* **Thư viện cốt lõi đã kiểm chứng:** `rasterio 1.5.2`, `rio-cogeo 7.0.4`, `pyproj 3.8.0`, `shapely 2.2.0`, `titiler-core / titiler-application 2.4.0`, `fastapi 0.162.2`, `uvicorn 0.54.0`, `ultralytics 8.4.208`, `folium 0.20.0`.
* **Mô hình AI & Tham số:** `yolov8n.pt`, kích thước cửa sổ $640 \times 640$, bước trượt $500$ pixel; ngưỡng tin cậy `conf = 0.20` (trong Notebook) / `0.25` (mặc định CLI).

### 4.2. Kết quả kiểm thử tự động (Unit Tests)
Chạy lệnh `python -m unittest discover -s tests -v` trên môi trường `.venv` cho kết quả **4/4 test cases đạt (OK)** trong `0.010s`:

| Test Case | Nội dung kiểm tra | Kết quả |
| :--- | :--- | :--- |
| `test_config_paths` | Sinh đường dẫn chuẩn `odm_orthophoto.tif`, `odm_orthophoto_cog.tif`, `gcp_list.txt` từ `PipelineConfig` | `ok` |
| `test_coordinate_transformer` | Biến đổi Affine (`0.05 m/pixel`, `EPSG:32648`) từ pixel `(0, 0)` sang mét UTM và chiếu sang `WGS84` | `ok` |
| `test_geojson_feature_structure` | Cấu trúc `Feature` chuẩn GeoJSON (`Polygon` 5 đỉnh khép kín, `class`, `confidence`) | `ok` |
| `test_nms_boxes` | Thuật toán `nms_boxes` với `iou_threshold=0.5` loại bỏ box trùng lặp, giữ lại box điểm cao hơn | `ok` |

### 4.3. Kết quả đầu ra mẫu (`sample_outputs/`)
Dự án lưu sẵn kết quả chạy thực nghiệm tại thư mục `sample_outputs/`:
* **`sample_outputs/detections.geojson`:** Ghi nhận tổng cộng **227 đối tượng** được khoanh vùng và gán tọa độ WGS84 (`EPSG:4326`), gồm một số lớp tiêu biểu: `broccoli` (52), `umbrella` (27), `person` (25), `potted plant` (25), `kite` (19), `cell phone` (14), `bench` (7), `tv` (7), `car` (6), `suitcase` (6), `boat` (2), ...
* **`sample_outputs/webmap.html`:** Giao diện WebGIS hoàn chỉnh hiển thị mượt mà lớp nền OpenStreetMap, lớp raster trực giao UAV và lớp vector bounding box màu đỏ kèm popup tra cứu tên lớp, độ tin cậy (%) và tọa độ kinh/vĩ độ.

### 4.4. Đánh giá ưu điểm và hạn chế thực tế
* **Ưu điểm nổi bật:**
  * Quy trình thực hành trên Notebook minh bạch, dễ theo dõi từng bước biến đổi dữ liệu (từ ảnh thô $\rightarrow$ GeoTIFF/COG $\rightarrow$ TileJSON $\rightarrow$ GeoJSON $\rightarrow$ Webmap).
  * Hai chế độ hiển thị Folium (Base64 an toàn qua HTTPS) và Leaflet JS (TiTiler Dynamic Tiling độ nét cao) giải quyết linh hoạt cả môi trường học tập lẫn triển khai web.
  * Hệ thống có sẵn công cụ CLI và script `odm.sh` để tái sử dụng cho nhiều bộ dữ liệu khác nhau.
* **Hạn chế quan sát được từ thực nghiệm:**
  1. **Độ chính xác phân lớp khi dùng `yolov8n.pt` gốc:** Vì trọng số mặc định được huấn luyện trên tập dữ liệu **COCO** (góc chụp ngang mặt đất), khi áp dụng lên ảnh UAV chụp thẳng đứng từ trên cao (*nadir*), mô hình dễ nhận diện nhầm tán cây/cụm thực vật thành `broccoli` (52 lần) hoặc `potted plant` (25 lần).
  2. **Trùng lặp box trong vòng lặp Notebook:** Trong Cell 14 của Notebook, các box phát hiện ở vùng chồng lấn $22\%$ giữa hai cửa sổ trượt chưa chạy thêm bước lọc Spatial NMS hậu kỳ (điểm này đã được bổ sung trong công cụ CLI `main.py detect`).

---

## Chương 5. Kết luận & Hướng phát triển

### 5.1. Kết luận
Đồ án đã xây dựng thành công hệ thống **`UAV-WebGIS-AI`** hoàn chỉnh theo kiến trúc Cloud-Native Geospatial hiện đại: từ ghép ảnh trắc địa OpenDroneMap, chuẩn hóa Cloud Optimized GeoTIFF, phục vụ bản đồ động bằng TiTiler, nhận diện đối tượng giữ nguyên độ phân giải bằng YOLOv8 Sliding Window, đến không gian hóa tọa độ chuẩn WGS84 GeoJSON và trực quan hóa WebGIS với Folium / Leaflet JS. Toàn bộ quy trình được kiểm chứng qua Notebook thực hành, bộ công cụ CLI (`main.py`), script `scripts/odm.sh` và bộ Unit Tests tự động.

### 5.2. Hướng phát triển tiếp theo
1. **Huấn luyện / Fine-tune mô hình chuyên dụng cho ảnh UAV:** Thay thế trọng số COCO bằng mô hình YOLOv8 (hoặc **YOLOv8-OBB** với hộp bao xoay) được fine-tune trên các bộ dữ liệu viễn thám góc nhìn từ trên cao như **VisDrone**, **DOTA** hoặc **xView** để loại bỏ nhận diện nhầm.
2. **Bổ sung Spatial NMS và Batch Inference vào Notebook:** Tích hợp lọc `nms_boxes` vào Cell 14 hoặc gọi trực tiếp `YOLOSlidingDetector` để đồng bộ chất lượng đầu ra giữa Notebook và CLI.
3. **Mở rộng quy mô triển khai (Production):** Lưu trữ COG trên Object Storage (MinIO / AWS S3), lưu GeoJSON vào cơ sở dữ liệu không gian **PostGIS**, và dùng **YOLOv8-seg** để tính trực tiếp diện tích mặt đất ($m^2$) của từng đối tượng được phát hiện.

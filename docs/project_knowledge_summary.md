# 🛰️ BẢN TỔNG HỢP KIẾN THỨC TOÀN DIỆN DỰ ÁN UAV-WebGIS-AI
> **Tài liệu chuẩn bị báo cáo, thuyết trình & bảo vệ đồ án / chuyên đề**  
> *Dự án: Industrial Geospatial AI & WebGIS Pipeline (WebODM ➔ GDAL/COG ➔ TiTiler ➔ YOLOv8 ➔ Leaflet JS)*

---

## 📑 MỤC LỤC
1. [Tổng quan dự án & Bài toán giải quyết](#1-tổng-quan-dự-án--bài-toán-giải-quyết)
2. [Từ điển từ khóa cốt lõi (Terminology & Keywords Glossary)](#2-từ-điển-từ-khóa-cốt-lõi-terminology--keywords-glossary)
   - [Nhóm 1: Trắc địa ảnh & Xử lý ảnh UAV (Photogrammetry)](#nhóm-1-trắc-địa-ảnh--xử-lý-ảnh-uav-photogrammetry)
   - [Nhóm 2: Định dạng & Tiêu chuẩn dữ liệu GIS (Data Standards)](#nhóm-2-định-dạng--tiêu-chuẩn-dữ-liệu-gis-data-standards)
   - [Nhóm 3: Hệ quy chiếu & Tọa độ không gian (Georeferencing & Projections)](#nhóm-3-hệ-quy-chiếu--tọa-độ-không-gian-georeferencing--projections)
   - [Nhóm 4: Máy chủ bản đồ & WebGIS (Map Servers & WebGIS)](#nhóm-4-máy-chủ-bản-đồ--webgis-map-servers--webgis)
   - [Nhóm 5: Thị giác máy tính & AI Viễn thám (Computer Vision & GeoAI)](#nhóm-5-thị-giác-máy-tính--ai-viễn-thám-computer-vision--geoai)
3. [Kiến trúc hệ thống 5 giai đoạn cốt lõi](#3-kiến-trúc-hệ-thống-5-giai-đoạn-cốt-lõi)
4. [Các công thức toán học & Thuật toán trọng tâm](#4-các-công-thức-toán-học--thuật-toán-trọng-tâm)
5. [So sánh công nghệ & Quyết định thiết kế kiến trúc](#5-so-sánh-công-nghệ--quyết-định-thiết-kế-kiến-trúc)
6. [Bộ câu hỏi phản biện & Hướng dẫn trả lời (Defense Q&A)](#6-bộ-câu-hỏi-phản-biện--hướng-dẫn-trả-lời-defense-qa)
7. [Kịch bản thuyết trình & Chiến lược báo cáo ấn tượng](#7-kịch-bản-thuyết-trình--chiến-lược-báo-cáo-ấn-tượng)

---

## 1. Tổng quan dự án & Bài toán giải quyết

### 1.1. Mục tiêu dự án
Dự án **UAV-WebGIS-AI** xây dựng một quy trình công nghiệp tự động hóa khép kín (**End-to-End Industrial Pipeline**) từ lúc tiếp nhận dữ liệu ảnh thô chụp từ flycam/drone đến khi xuất bản thành một ứng dụng bản đồ Web tương tác thông minh hỗ trợ nhận diện đối tượng bằng trí tuệ nhân tạo.

### 1.2. Ba bài toán thực tế & Thách thức kỹ thuật lớn nhất

```text
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ THÁCH THỨC 1: Dữ liệu ảnh UAV siêu lớn (Gigapixel, hàng chục GB)                       │
│ ➔ Hạn chế: Web không thể tải cả file TIFF về trình duyệt; RAM máy chủ bị tràn.         │
│ ➔ Giải pháp: Chuẩn hóa Cloud Optimized GeoTIFF (COG) + TiTiler Dynamic Tile Server.   │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ THÁCH THỨC 2: Mô hình AI (YOLO) co ảnh làm mất chi tiết đối tượng nhỏ                   │
│ ➔ Hạn chế: YOLO chuẩn nhận ảnh 640x640; nếu ép cả ảnh lớn vào sẽ biến xe/người thành 1px. │
│ ➔ Giải pháp: Kỹ thuật trượt cửa sổ (Sliding Window Tiling) kèm Spatial NMS.            │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ THÁCH THỨC 3: AI chỉ nhận diện tọa độ Pixel, không có giá trị địa lý                    │
│ ➔ Hạn chế: Bounding box [x, y, w, h] chỉ là số pixel trên màn hình, không biết ở đâu.  │
│ ➔ Giải pháp: Thuật toán Georeferencing biến đổi Affine Pixel ➔ UTM ➔ WGS84 GeoJSON.     │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Từ điển từ khóa cốt lõi (Terminology & Keywords Glossary)

### Nhóm 1: Trắc địa ảnh & Xử lý ảnh UAV (Photogrammetry)

* **UAV (Unmanned Aerial Vehicle)**: Máy bay không người lái (drone/flycam), phương tiện bay thu thập ảnh mặt đất với độ phân giải siêu cao (cỡ vài cm/pixel).
* **Photogrammetry (Trắc địa ảnh)**: Khoa học và công nghệ trích xuất thông tin hình học, đo đạc tọa độ 3D và lập bản đồ từ tập hợp các bức ảnh chụp chồng phủ.
* **SfM (Structure from Motion)**: Thuật toán thị giác máy tính ước tính đồng thời cấu trúc 3D của cảnh quan và vị trí/góc quay của camera từ tập hợp ảnh 2D chụp nối tiếp có độ chồng phủ cao (thường overlap 70-80%).
* **Bundle Adjustment (Bình sai khối)**: Quá trình tối ưu hóa phi tuyến tính toàn cục nhằm hiệu chỉnh đồng thời tọa độ 3D của các điểm mây điểm (point cloud) và tham số camera (nội suy ma trận camera, tiêu cự, độ méo ống kính, vị trí không gian) để giảm thiểu sai số chiếu lại (re-projection error).
* **Orthophoto / Orthomosaic (Ảnh trực giao)**: Ảnh ghép từ nhiều ảnh con chụp từ trên không, đã được nắn chỉnh hình học để triệt tiêu độ biến dạng do độ nghiêng của camera và địa hình gồ ghề. Trên ảnh trực giao, mọi điểm đều có cùng một tỷ lệ hình học như trên bản đồ phẳng.
* **GSD (Ground Sample Distance)**: Khoảng cách mẫu mặt đất – khoảng cách thực tế ngoài hiện địa tương ứng với tâm của hai pixel liền kề trên ảnh (ví dụ: $GSD = 3 \text{ cm/pixel}$). GSD càng nhỏ thì ảnh càng chi tiết.
* **GCP (Ground Control Point - Điểm khống chế mặt đất)**: Các điểm đo đạc thực tế ngoài hiện trường bằng thiết bị đo trắc địa vệ tinh có độ chính xác cao (GNSS RTK 2 tần số, sai số $< 2 \text{ cm}$). GCP được dùng làm tọa độ chuẩn để neo và bình sai mô hình trong quá trình SfM.
* **Direct Georeferencing**: Định vị trực tiếp chỉ dựa vào tọa độ GPS lưu trong thẻ EXIF của từng bức ảnh drone (sai số GPS dân dụng thường từ $2 - 5 \text{ m}$).
* **Doming Effect (Hiệu ứng uốn cong lòng chảo)**: Hiện tượng biến dạng hình học xảy ra khi chỉ dùng GPS drone chụp phương thẳng đứng nối tiếp; lỗi ước lượng tiêu cự camera làm cho mô hình bề mặt bị cong vênh như hình lòng chảo. Đưa GCP vào giải quyết triệt để lỗi này.
* **DSM (Digital Surface Model)**: Mô hình bề mặt số – mô phỏng toàn bộ các đối tượng tự nhiên và nhân tạo trên mặt đất (cây cối, tòa nhà, xe cộ, dây điện).
* **DTM (Digital Terrain Model)**: Mô hình địa hình số – chỉ mô phỏng bề mặt địa hình trần (bare earth) sau khi đã loại bỏ cây cối và công trình.

---

### Nhóm 2: Định dạng & Tiêu chuẩn dữ liệu GIS (Data Standards)

* **GeoTIFF**: Định dạng file ảnh TIFF có nhúng thêm thẻ siêu dữ liệu địa lý (**GeoKeys**): hệ quy chiếu (CRS), ma trận vị trí không gian (GeoTransform), giá trị NoData.
* **COG (Cloud Optimized GeoTIFF)**: Định dạng GeoTIFF được tổ chức lại bên trong theo chuẩn điện toán đám mây với 2 đặc tính:
  1. *Internal Tiling*: Chia ảnh thành các khối vuông nhỏ ($256\times 256$ hoặc $512\times 512$ pixel) thay vì lưu theo dòng kẻ liên tục (*scanline*).
  2. *Pyramid Overviews (Kim tự tháp ảnh đa tỷ lệ)*: Chứa sẵn các tầng ảnh thu nhỏ (tỷ lệ $\frac{1}{2}, \frac{1}{4}, \frac{1}{8}, \frac{1}{16}\dots$).
* **HTTP GET Range Request**: Giao thức mạng cho phép máy khách (client) chỉ gửi yêu cầu lấy một đoạn byte cụ thể trong file lưu trên server/S3 (ví dụ `Range: bytes=1024-4096`) thay vì phải tải cả file gigabyte về. Đây là chìa khóa giúp COG tải cực nhanh trên web.
* **GeoJSON**: Định dạng trao đổi dữ liệu không gian dạng text chuẩn mở dựa trên JSON (chuẩn RFC 7946). Biểu diễn các đối tượng hình học (`Point`, `LineString`, `Polygon`, `MultiPolygon`) kèm các thuộc tính phi không gian (`properties`).
* **FeatureCollection**: Cấu trúc bao ngoài chuẩn của GeoJSON, chứa danh sách các `Feature`. Trong dự án này, mỗi bounding box của xe cộ/đối tượng được biểu diễn dưới dạng 1 Feature có hình học là `Polygon` 4 đỉnh.

---

### Nhóm 3: Hệ quy chiếu & Tọa độ không gian (Georeferencing & Projections)

* **CRS (Coordinate Reference System - Hệ quy chiếu tọa độ)**: Khung tham chiếu toán học dùng để xác định vị trí của các điểm trên bề mặt Trái Đất.
* **WGS84 (World Geodetic System 1984 - Mã EPSG:4326)**: Hệ quy chiếu trắc địa toàn cầu dựa trên bề mặt elipxoit WGS84. Đơn vị đo là **độ thập phân** (Kinh độ `Longitude`, Vĩ độ `Latitude`). Dùng cho GPS toàn cầu và file GeoJSON.
* **UTM (Universal Transverse Mercator - EPSG:326xx / 327xx)**: Hệ tọa độ phẳng chiếu hình trụ ngang đồng góc, chia Trái Đất thành 60 múi (mỗi múi $6^\circ$). Đơn vị đo là **mét** (Easting, Northing). Thuận tiện cho việc tính diện tích, khoảng cách và nắn chỉnh ảnh trực giao.
* **Web Mercator (Pseudo-Mercator - Mã EPSG:3857)**: Hệ quy chiếu chuẩn dùng cho hầu hết các bản đồ web thương mại (Google Maps, OpenStreetMap, Bing Maps). Bản đồ được chiếu phẳng lên hình vuông, đơn vị mét.
* **Affine Transformation (Biến đổi Affine)**: Phép biến đổi hình học 2D bảo toàn đường thẳng và tỷ lệ song song, bao gồm tịnh tiến (*translation*), quay (*rotation*), co giãn (*scaling*) và trượt (*shearing*).
* **GeoTransform Matrix**: Ma trận 6 tham số trong GDAL/Rasterio dùng để ánh xạ từ tọa độ pixel $(x, y)$ sang tọa độ thực tế $(X, Y)$ trên bản đồ.
* **Pyproj**: Thư viện Python giao tiếp với thư viện C `PROJ`, chuyên dùng để chuyển đổi tọa độ giữa các hệ quy chiếu khác nhau (ví dụ: chuyển từ UTM sang WGS84).

---

### Nhóm 4: Máy chủ bản đồ & WebGIS (Map Servers & WebGIS)

* **WebGIS**: Hệ thống thông tin địa lý được tích hợp trên nền tảng mạng máy tính (Web), cho phép người dùng truy cập, hiển thị, truy vấn và tương tác với dữ liệu bản đồ qua trình duyệt.
* **Slippy Map / XYZ Tile Grid**: Chuẩn bản đồ trượt phân mảnh lưới. Toàn bộ bản đồ thế giới ở mức thu phóng $z$ được chia thành $2^z \times 2^z$ ô ảnh vuông $256\times 256$ pixel, định danh theo bộ tọa độ `(z, x, y)`.
* **Static Tiling (Chia lưới tĩnh)**: Phương pháp truyền thống (dùng lệnh `gdal2tiles.py`) cắt ảnh trước thành hàng chục ngàn/hàng triệu file ảnh nhỏ lưu vào các thư mục lồng nhau `/z/x/y.png` trên ổ cứng. Nhược điểm: tốn dung lượng, lâu, không linh hoạt.
* **Dynamic Tiling (Chia lưới động)**: Công nghệ hiện đại (đại diện là **TiTiler**). Không lưu bất kỳ file tile nào ra ổ đĩa; khi trình duyệt yêu cầu ô `/{z}/{x}/{y}.png`, server đọc đúng vùng byte tương ứng từ file COG qua HTTP Range Request, render tức thời trong RAM và trả về.
* **TiTiler**: Dynamic Tile Server mã nguồn mở hiện đại, hiệu năng cực cao viết bằng **FastAPI** và **rio-tiler**, hỗ trợ Cloud Native Geospatial.
* **Daemon Thread (Tiến trình nền)**: Kỹ thuật luồng trong Python cho phép khởi chạy máy chủ TiTiler/Uvicorn chạy ngầm mà không làm đóng băng (block) tiến trình chính (Jupyter Notebook hay CLI).
* **Leaflet JS**: Thư viện JavaScript mã nguồn mở phổ biến hàng đầu thế giới, dung lượng siêu nhẹ (~42KB), chuyên dùng để hiển thị bản đồ số tương tác trên nền tảng di động và web.
* **Folium**: Thư viện Python đóng gói Leaflet JS, cho phép lập trình viên tạo và tương tác với bản đồ Leaflet trực tiếp bên trong Jupyter Notebook.

---

### Nhóm 5: Thị giác máy tính & AI Viễn thám (Computer Vision & GeoAI)

* **GeoAI (Geospatial Artificial Intelligence)**: Sự giao thoa giữa Khoa học thông tin địa lý (GIS) và Trí tuệ nhân tạo (AI), ứng dụng học máy/học sâu để phân tích dữ liệu không gian.
* **YOLOv8 (You Only Look Once version 8)**: Kiến trúc mạng nơ-ron học sâu phát hiện đối tượng (Object Detection) theo thời gian thực hàng đầu của Ultralytics, có cấu trúc Anchor-free giúp tối ưu tốc độ và độ chính xác.
* **Sliding Window Tiling (Kỹ thuật cửa sổ trượt)**: Phương pháp chia nhỏ một bức ảnh viễn thám khổng lồ thành các ô ảnh vuông nhỏ hơn (ví dụ: $640\times 640$ pixel) để đưa qua mô hình YOLO, giữ nguyên 100% độ phân giải chi tiết ban đầu của ảnh.
* **Stride (Bước trượt)**: Khoảng cách dịch chuyển của cửa sổ trượt theo chiều ngang và dọc (ví dụ: $stride = 500 \text{ pixel}$).
* **Overlap (Độ chồng lấn)**: Tỷ lệ giao nhau giữa hai cửa sổ trượt kế tiếp ($Overlap = \frac{640 - 500}{640} \approx 21.8\%$). Độ chồng lấn này đảm bảo những vật thể nằm đúng vào vạch phân cách giữa hai ô không bị cắt đôi hay nhận diện sót.
* **Bounding Box (Hộp bao)**: Hình chữ nhật bao quanh vật thể được nhận diện, biểu diễn bằng tọa độ góc $[x_{min}, y_{min}, x_{max}, y_{max}]$ hoặc tâm và kích thước $[x_c, y_c, w, h]$.
* **IoU (Intersection over Union)**: Chỉ số đo lường tỷ lệ trùng khớp giữa 2 bounding box, tính bằng diện tích phần giao chia cho diện tích phần hợp:
  $$IoU = \frac{\text{Area of Overlap}}{\text{Area of Union}}$$
* **NMS (Non-Maximum Suppression - Triệt tiêu cực đại cục bộ)**: Thuật toán lọc bỏ các bounding box bị dự đoán lặp lại trên cùng một đối tượng.
* **Spatial NMS**: Ứng dụng NMS trên toàn ảnh sau khi ghép các cửa sổ trượt lại với nhau để loại bỏ các box trùng lặp ở vùng chồng phủ ($overlap$) giữa các ô trượt liền kề.
* **Confidence Threshold**: Ngưỡng độ tin cậy tối thiểu (ví dụ: $0.25$) để giữ lại một kết quả nhận diện của mô hình.

---

## 3. Kiến trúc hệ thống 5 giai đoạn cốt lõi

Quy trình hoạt động của dự án gồm 5 giai đoạn liên hoàn, dòng chảy dữ liệu chuẩn xác:

```mermaid
flowchart TD
    subgraph G1["Giai đoạn 1: Dựng ảnh trắc địa (Photogrammetry)"]
        direction TB
        A1["Tập ảnh UAV con (.JPG/.TIF)<br>Mang thẻ GPS EXIF"]
        A2["File điểm khống chế mặt đất<br>gcp_list.txt (RTK độ chính xác cm)"]
        B1["OpenDroneMap Engine (Docker / CLI)<br>SfM ➔ Bundle Adjustment ➔ Nắn chỉnh"]
        B2[("odm_orthophoto.tif<br>(GeoTIFF nguyên bản)")]
        A1 --> B1
        A2 --> B1
        B1 --> B2
    end

    subgraph G2["Giai đoạn 2: Tối ưu hóa COG & Metadata"]
        direction TB
        C1["Đọc CRS & GeoTransform<br>(Rasterio)"]
        C2["Tạo cấu trúc Tiling 256x256<br>& Pyramid Overviews (GDAL)"]
        C3[("odm_orthophoto_cog.tif<br>(Cloud Optimized GeoTIFF)")]
        B2 --> C1 --> C2 --> C3
    end

    subgraph G3["Giai đoạn 3: Máy chủ Tile động (Dynamic Tile Server)"]
        direction TB
        D1["Khởi chạy TiTiler / Uvicorn<br>(Background Daemon Thread)"]
        D2["Nhận HTTP GET Range Request<br>từ Webmap Client"]
        D3["Cắt & Render tức thì XYZ Tiles<br>Endpoint: /cog/tiles/.../{z}/{x}/{y}.png"]
        D1 --> D2 --> D3
    end

    subgraph G4["Giai đoạn 4: AI Inference & Không gian hóa (GeoAI)"]
        direction TB
        E1["Cắt ô trượt Sliding Window<br>(Kích thước 640x640, Stride 500)"]
        E2["Inference nhận diện vật thể<br>(YOLOv8 Engine)"]
        E3["Lọc trùng lặp không gian<br>(Spatial NMS IoU > 0.45)"]
        E4["Biến đổi Affine & Chiếu tọa độ<br>Pixel ➔ UTM ➔ WGS84"]
        E5[("detections.geojson<br>(FeatureCollection EPSG:4326)")]
        E1 --> E2 --> E3 --> E4 --> E5
    end

    subgraph G5["Giai đoạn 5: Trực quan hóa WebGIS tương tác"]
        direction TB
        F1["Lớp 1: Base Map OSM"]
        F2["Lớp 2: Raster TiTiler XYZ Tiles"]
        F3["Lớp 3: Vector Bounding Box GeoJSON"]
        F4["Bản đồ tương tác đa tầng<br>(Leaflet JS HTML5 / Folium)"]
        F1 --> F4
        F2 --> F4
        F3 --> F4
    end

    C3 -. Đọc Range Request .-> D2
    C3 -. Đọc mảng Pixel .-> E1
    D3 --> F2
    E5 --> F3
```

### Bảng chi tiết 5 giai đoạn:

| Giai đoạn | Tên module code | Công nghệ chính | Đầu vào (Input) | Đầu ra (Output) | Vai trò khoa học kỹ thuật |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | `src/orthomosaic/odm_runner.py` | OpenDroneMap (ODM CLI / Docker) | Ảnh drone `.JPG` + `gcp_list.txt` | `odm_orthophoto.tif` & `dsm.tif` | Tái tạo SfM 3D, hiệu chỉnh sai số trắc địa bằng GCP, xuất ảnh trực giao. |
| **2** | `src/cog/converter.py` | GDAL (`gdal_translate`) / Rasterio | GeoTIFF thông thường | `odm_orthophoto_cog.tif` | Cấu trúc khối Tiling $256\times 256$ và tháp ảnh Overviews, chuẩn bị cho Cloud Native. |
| **3** | `src/server/titiler_server.py` | FastAPI + TiTiler + Uvicorn | `odm_orthophoto_cog.tif` | Tile stream XYZ (`/{z}/{x}/{y}.png`) | Render tile bản đồ theo thời gian thực trong RAM, tiết kiệm 100% dung lượng cắt tile tĩnh. |
| **4** | `src/ai/detector.py` & `georeferencing.py` | YOLOv8 + Pyproj + Rasterio | COG raster (Tile $640\times 640$) | `detections.geojson` (EPSG:4326) | Nhận diện không làm co ảnh, chuyển đổi pixel sang kinh/vĩ độ địa lý WGS84. |
| **5** | `src/webgis/leaflet_exporter.py` & `folium_map.py` | Leaflet JS (v1.9.4) & Folium | OSM + Tile URL + GeoJSON | `webmap.html` / Folium Map | Hiển thị xếp chồng đa tầng (Base, Raster, Vector), tương tác popup và đo đạc. |

---

## 4. Các công thức toán học & Thuật toán trọng tâm

### 4.1. Ma trận biến đổi Affine (GeoTransform) từ Pixel sang Tọa độ phẳng UTM
Mỗi file GeoTIFF lưu trữ một ma trận Affine 6 tham số $GT = [GT_0, GT_1, GT_2, GT_3, GT_4, GT_5]$:
- $GT_0$: Tọa độ $X$ (Easting) của góc trên-bên-trái (Top-Left) bức ảnh.
- $GT_3$: Tọa độ $Y$ (Northing) của góc trên-bên-trái bức ảnh.
- $GT_1$: Kích thước pixel theo trục $X$ ($dx$, độ phân giải mặt đất theo phương ngang).
- $GT_5$: Kích thước pixel theo trục $Y$ ($dy$, luôn mang giá trị **âm** vì trục $Y$ ảnh quét từ trên xuống dưới, còn hệ UTM $Y$ hướng từ dưới lên Bắc).
- $GT_2, GT_4$: Góc xoay hoặc hệ số lệch (thường bằng 0 nếu ảnh đã được chuẩn hóa quay đúng hướng Bắc).

Công thức ánh xạ tọa độ điểm $(px, py)$ trên ảnh sang tọa độ mặt đất $(X_{proj}, Y_{proj})$:

$$\begin{pmatrix} X_{proj} \\ Y_{proj} \\ 1 \end{pmatrix} = \begin{pmatrix} GT_0 & GT_1 & GT_2 \\ GT_3 & GT_4 & GT_5 \\ 0 & 0 & 1 \end{pmatrix} \begin{pmatrix} px \\ py \\ 1 \end{pmatrix}$$

Tương đương với hệ phương trình:
$$X_{proj} = GT_0 + px \cdot GT_1 + py \cdot GT_2$$
$$Y_{proj} = GT_3 + px \cdot GT_4 + py \cdot GT_5$$

### 4.2. Phép chiếu tọa độ từ UTM sang WGS84 (Reprojection)
Sau khi có tọa độ phẳng $(X_{proj}, Y_{proj})$ (ví dụ: UTM Zone 15N - Đơn vị: mét), sử dụng thư viện `pyproj.Transformer`:

$$\text{pyproj.Transformer.from\_crs}("EPSG:32615", "EPSG:4326", \text{always\_xy}=True)$$

Hàm thực hiện phép chiếu ngược Gauss-Krüger/Transverse Mercator để chuyển về tọa độ elipxoit WGS84:
$$(X_{UTM}, Y_{UTM}) \xrightarrow{\text{Inverse Projection}} (\text{Longitude } \lambda, \text{Latitude } \varphi)$$

### 4.3. Công thức tính Độ phân giải mặt đất (Ground Sample Distance - GSD)
$$GSD = \frac{S_w \cdot H \cdot 100}{F \cdot I_w}$$
Trong đó:
- $GSD$: Khoảng cách mẫu mặt đất ($\text{cm/pixel}$).
- $S_w$: Chiều rộng vật lý của cảm biến camera ($\text{mm}$).
- $H$: Độ cao bay so với mặt đất ($\text{m}$).
- $F$: Tiêu cự thực tế của ống kính camera ($\text{mm}$).
- $I_w$: Chiều rộng bức ảnh tính bằng pixel.

### 4.4. Công thức Cửa sổ trượt (Sliding Window) & Độ chồng lấn (Overlap)
Cho cửa sổ có kích thước $W \times W$ ($640 \times 640$) và bước trượt $S$ ($stride = 500$):
$$\text{Tỷ lệ chồng lấn (Overlap Ratio)} = \frac{W - S}{W} = \frac{640 - 500}{640} = \frac{140}{640} \approx 21.875\%$$

Quy đổi tọa độ Bounding Box từ cục bộ trong tile $(bx_1, by_1)$ sang toàn ảnh lớn $(gx_1, gy_1)$:
$$gx_1 = x_{offset} + bx_1$$
$$gy_1 = y_{offset} + by_1$$

### 4.5. Thuật toán Non-Maximum Suppression (NMS) khử trùng lặp
Với 2 bounding box $A = [x_{1a}, y_{1a}, x_{2a}, y_{2a}]$ và $B = [x_{1b}, y_{1b}, x_{2b}, y_{2b}]$:

$$x_{\text{inter1}} = \max(x_{1a}, x_{1b}), \quad y_{\text{inter1}} = \max(y_{1a}, y_{1b})$$
$$x_{\text{inter2}} = \min(x_{2a}, x_{2b}), \quad y_{\text{inter2}} = \min(y_{2a}, y_{2b})$$
$$\text{Area}_{\text{inter}} = \max(0, x_{\text{inter2}} - x_{\text{inter1}}) \times \max(0, y_{\text{inter2}} - y_{\text{inter1}})$$
$$\text{Area}_A = (x_{2a} - x_{1a}) \times (y_{2a} - y_{1a})$$
$$\text{Area}_B = (x_{2b} - x_{1b}) \times (y_{2b} - y_{1b})$$
$$IoU(A, B) = \frac{\text{Area}_{\text{inter}}}{\text{Area}_A + \text{Area}_B - \text{Area}_{\text{inter}}}$$

Nếu $IoU(A, B) > \text{threshold}$ (thường chọn $0.45$) và cùng phân lớp đối tượng (`class`), box có điểm tin cậy thấp hơn sẽ bị loại bỏ.

---

## 5. So sánh công nghệ & Quyết định thiết kế kiến trúc

### 5.1. So sánh COG (Cloud Optimized GeoTIFF) vs Standard GeoTIFF

| Tiêu chí | GeoTIFF truyền thống (Scanline) | Cloud Optimized GeoTIFF (COG) |
| :--- | :--- | :--- |
| **Cấu trúc lưu trữ** | Các dải quét ngang liên tục từ trên xuống dưới | Khối vuông lát gạch $256\times 256$ hoặc $512\times 512$ |
| **Kim tự tháp ảnh (Overviews)** | Thường không có; phải tạo file `.ovr` rời rạc | Nhúng sẵn bên trong file theo cấp số nhân ($2, 4, 8, 16\dots$) |
| **Cách truyền dữ liệu Web** | Bắt buộc tải **toàn bộ 100% file** (hàng trăm MB - GB) về máy khách mới mở được | Chỉ tải các byte tương ứng đúng vùng màn hình qua **HTTP GET Range Requests** |
| **Tiêu tốn băng thông** | Rất cao, dễ nghẽn mạng | Tối ưu tuyệt đối (chỉ tải vài KB đến vài MB) |
| **Tương thích Cloud Storage** | Kém | Hoàn hảo cho AWS S3, Google Cloud Storage, Azure Blob |

### 5.2. So sánh TiTiler (Dynamic Tiling) vs GDAL2Tiles (Static Tiling)

| Tiêu chí | Cắt Tile tĩnh (`gdal2tiles.py`) | Máy chủ Tile động (`TiTiler`) |
| :--- | :--- | :--- |
| **Cơ chế hoạt động** | Cắt trước toàn bộ ảnh thành hàng chục ngàn file nhỏ `.png` ra ổ cứng | Đọc trực tiếp từ file COG và render tức thời trong bộ nhớ RAM khi có yêu cầu |
| **Thời gian tiền xử lý** | Mất từ hàng chục phút đến nhiều giờ để cắt tile | **0 giây** (Chỉ mất vài giây convert COG) |
| **Dung lượng ổ cứng** | Tốn gấp 1.5 – 3 lần dung lượng file gốc (sinh ra hàng triệu inode/file con) | **Không tốn thêm bất kỳ byte nào** |
| **Khả năng cập nhật** | Rất khó khăn; nếu ảnh thay đổi phải cắt lại từ đầu | Tức thì; chỉ cần trỏ đường dẫn file COG mới vào URL |
| **Hỗ trợ phân tích phổ** | Cố định chỉ hiển thị ảnh RGB | Hỗ trợ tính toán dải phổ động (NDVI, NDWI, ColorMap...) ngay trên URL |

### 5.3. So sánh Sliding Window vs Resize ảnh toàn cục cho mô hình YOLO

| Tiêu chí | Co ảnh toàn cục (Global Resize) | Kỹ thuật Cửa sổ trượt (Sliding Window) |
| :--- | :--- | :--- |
| **Kích thước đầu vào** | Nén ảnh gốc $10000\times 10000$ về $640\times 640$ | Cắt từng ô $640\times 640$ giữ nguyên tỷ lệ 1:1 pixel ảnh gốc |
| **Độ phân giải chi tiết** | Bị suy giảm hàng trăm lần | **Giữ nguyên 100%** độ phân giải gốc của camera UAV |
| **Khả năng bắt vật nhỏ** | Hầu như bỏ sót toàn bộ ô tô, người, tàu bè | Nhận diện chính xác từng chiếc xe, nắp cống, chi tiết nhỏ |
| **Độ trễ tính toán** | Chạy 1 lần cực nhanh | Chạy $N$ lần lặp (khắc phục bằng batch inference hoặc GPU) |

---

## 6. Bộ câu hỏi phản biện & Hướng dẫn trả lời (Defense Q&A)

Dưới đây là tập hợp các câu hỏi trọng tâm mà Hội đồng chấm đồ án, Thầy/Cô hoặc Chuyên gia kỹ thuật thường chất vấn nhất:

#### ❓ Câu 1: Tại sao phải dùng điểm khống chế mặt đất (GCP) ngay trong quá trình chạy ODM (Bundle Adjustment) mà không xuất ảnh ra rồi dùng phần mềm GIS (QGIS, ArcGIS) nắn chỉnh 2D (Georeferencer)?
> **Trả lời:**  
> Vì nắn chỉnh 2D sau khi đã xuất ảnh chỉ là phép biến đổi hình học phẳng (Affine/Polynomial) kéo dãn bề mặt 2 chiều. Nó **không thể sửa được lỗi uốn cong không gian 3D (Doming Effect)** phát sinh do sai số tích lũy tiêu cự và góc nghiêng của camera khi bay chụp.  
> Khi đưa file `gcp_list.txt` vào ngay từ đầu, ODM nạp tọa độ đo chuẩn này trực tiếp vào hệ phương trình phi tuyến **Bundle Adjustment**, tối ưu hóa đồng thời tọa độ 3D của các điểm mây điểm và tham số nội/ngoại camera, giúp mô hình đạt độ chính xác trắc địa tuyệt đối cấp độ centimet trên toàn bộ địa hình gồ ghề.

#### ❓ Câu 2: Trình bày sự khác biệt giữa hệ tọa độ WGS84 (EPSG:4326) và UTM (ví dụ EPSG:32615)? Tại sao thuật toán AI phải đổi qua lại giữa hai hệ này?
> **Trả lời:**  
> - **WGS84 (EPSG:4326):** Là hệ tọa độ cầu/elipxoit địa lý toàn cầu, đơn vị đo là **Độ thập phân** (Latitude/Longitude). Nhược điểm: chiều dài của $1^\circ$ kinh độ thay đổi theo vĩ độ, không dùng đơn vị mét nên không thể áp dụng trực tiếp phép tính khoảng cách tỷ lệ đều trên ảnh.  
> - **UTM (Universal Transverse Mercator):** Là hệ tọa độ phẳng chiếu hình trụ ngang, chia múi $6^\circ$, đơn vị đo là **Mét** ($X$ Easting, $Y$ Northing).  
> - **Lý do chuyển đổi:** Ma trận `GeoTransform` của file ảnh viễn thám UAV được tính toán theo hệ quy chiếu phẳng UTM để đảm bảo mỗi pixel có kích thước cố định bằng mét (ví dụ $dx = 0.05 \text{ m}$). Vì vậy, từ pixel ta bắt buộc phải dùng Affine ra tọa độ UTM mét trước, sau đó mới dùng `pyproj` chiếu sang WGS84 (Kinh/Vĩ độ) vì chuẩn quốc tế của GeoJSON và Webmap (Leaflet) bắt buộc dùng WGS84.

#### ❓ Câu 3: Kỹ thuật HTTP Range Request trong COG hoạt động như thế nào để giúp bản đồ web mượt mà?
> **Trả lời:**  
> Thay vì gửi yêu cầu tải toàn bộ file GeoTIFF qua HTTP thông thường, thư viện client/TiTiler gửi một HTTP Header có dạng: `Range: bytes=start_byte-end_byte`.  
> Do file COG được định dạng sẵn với bảng chỉ mục (Header Index) ở đầu file và chia thành các khối $256\times 256$, TiTiler chỉ cần đọc Header để biết ô ảnh cần tìm ở vị trí byte thứ mấy, sau đó gửi HTTP Range Request để chỉ kéo đúng vài chục KB của ô đó về xử lý. Điều này giúp tải ảnh tức thời mà không phụ thuộc vào kích thước tổng của file (dù file nặng 1GB hay 100GB thì tốc độ xem một vùng nhỏ vẫn như nhau).

#### ❓ Câu 4: Khi dùng kỹ thuật Sliding Window, làm sao xử lý trường hợp một chiếc xe hơi nằm đúng ở ranh giới giữa 2 ô cắt và bị cắt đôi?
> **Trả lời:**  
> Em giải quyết vấn đề này bằng 2 cơ chế phối hợp:  
> 1. **Thiết lập độ chồng lấn (Overlap):** Đặt kích thước cửa sổ là $640$, bước trượt $stride = 500$, tạo ra vùng giao nhau rộng $140 \text{ pixel}$ (~$22\%$). Nhờ vùng đệm này, chiếc xe dù bị cắt mép ở ô thứ nhất thì chắc chắn sẽ nằm trọn vẹn bên trong phần thân của ô thứ hai liền kề.  
> 2. **Khử trùng lặp bằng Spatial NMS:** Khi chiếc xe được nhận diện ở cả 2 ô liền kề, thuật toán quy đổi cả 2 box về hệ pixel toàn cục của ảnh lớn, sau đó chạy thuật toán Non-Maximum Suppression với ngưỡng $IoU = 0.45$ để giữ lại duy nhất một bounding box có độ tin cậy (`confidence`) cao nhất.

#### ❓ Câu 5: Tại sao không dùng `gdal2tiles.py` để cắt gạch tĩnh mà lại sử dụng kiến trúc TiTiler Dynamic Tile Server?
> **Trả lời:**  
> - Phương pháp cắt gạch tĩnh `gdal2tiles.py` tạo ra hàng vạn file nhỏ `.png` trên đĩa cứng, gây nghẽn I/O hệ thống file, tiêu tốn gấp đôi dung lượng lưu trữ và mất nhiều giờ đồng hồ tiền xử lý.  
> - Sử dụng TiTiler kết hợp COG là **tiêu chuẩn kiến trúc Cloud-Native hiện đại nhất hiện nay** (được NASA, USGS và Planet Labs tin dùng). Ta chỉ cần lưu duy nhất một file COG. TiTiler render tile động trong RAM theo luồng đa nhiệm, hỗ trợ cập nhật ảnh tức thời và có khả năng scale mở rộng không giới hạn trên môi trường container hóa (Docker/Kubernetes).

#### ❓ Câu 6: Trong file GeoJSON xuất ra, cấu trúc hình học được lưu dưới dạng nào và chứa những thông tin thuộc tính gì?
> **Trả lời:**  
> - Hình học (`geometry`): Được lưu dưới dạng `Polygon` gồm 5 cặp tọa độ $[Lon, Lat]$ khép kín (đỉnh 1 $\rightarrow$ 2 $\rightarrow$ 3 $\rightarrow$ 4 $\rightarrow$ 1) bao quanh đối tượng trên mặt đất theo chuẩn EPSG:4326.  
> - Thuộc tính (`properties`): Chứa ID đối tượng, tên lớp phân loại (`class`), độ tin cậy nhận diện tính theo phần trăm (`confidence`), tọa độ tâm kinh vĩ (`center_lon`, `center_lat`) và tọa độ pixel cục bộ gốc trên ảnh lớn (`bbox_pixel`).

---

## 7. Kịch bản thuyết trình & Chiến lược báo cáo ấn tượng

### 7.1. Phân bổ thời gian gợi ý cho bài báo cáo (10 – 12 phút)

* **Phút 1 – 2 (Đặt vấn đề & Mục tiêu):**
  - Giới thiệu nhu cầu giám sát thực địa bằng UAV trong đô thị/giao thông/nông nghiệp.
  - Nêu 3 nút thắt cổ chai: Kích thước ảnh khổng lồ, AI làm mất chi tiết khi co ảnh, khó khăn khi đưa tọa độ pixel lên bản đồ số.
* **Phút 3 – 5 (Kiến trúc hệ thống & Điểm nhấn công nghệ):**
  - Trình chiếu sơ đồ 5 giai đoạn liên hoàn (SfM ➔ COG ➔ TiTiler ➔ YOLO ➔ Leaflet).
  - Nhấn mạnh điểm đột phá: Sử dụng chuẩn **Cloud Optimized GeoTIFF (COG)** và **TiTiler Dynamic Tiling**.
* **Phút 6 – 8 (Giải thuật AI & Toán học Không gian hóa):**
  - Trình bày kỹ thuật Sliding Window ($640\times 640$, stride $500$).
  - Giải thích công thức Affine Transform và phép chiếu Pyproj để đưa hộp bao lên hệ tọa độ quốc tế WGS84.
* **Phút 9 – 10 (Demo sản phẩm thực tế):**
  - Mở file `sample_outputs/webmap.html` trên trình duyệt:
    + Thu phóng đa cấp độ (từ góc nhìn toàn cảnh xuống sát nóc xe hơi).
    + Bật/tắt Layer Control: Lớp nền OSM, Lớp ảnh trực giao UAV, Lớp Bounding Box đỏ của AI.
    + Nhấp vào một chiếc xe để popup hiện thông tin: Tên đối tượng, Độ tin cậy (%), Tọa độ GPS chính xác.
* **Phút 11 – 12 (Kết luận & Hướng phát triển):**
  - Tổng kết các kết quả đạt được (hệ thống chạy tự động bằng 1 lệnh CLI `uav-pipeline run-all`).
  - Hướng mở rộng: Tích hợp mô hình Segmentation phân đoạn diện tích (YOLOv8-seg), phát triển dashboard phân tích mật độ giao thông theo chuỗi thời gian.

---

> [!TIP]
> **Lời khuyên khi bảo vệ đồ án:**  
> Luôn nhấn mạnh tính **khép kín (End-to-End)** và tính **chuẩn công nghiệp (Industrial Grade)** của dự án. Hệ thống không chỉ dừng lại ở mô hình học máy trên Jupyter Notebook mà đã được module hóa hoàn chỉnh (`src/`), có CLI lệnh, có unit test và có giao diện bản đồ web thực tế sẵn sàng triển khai trên server đám mây.

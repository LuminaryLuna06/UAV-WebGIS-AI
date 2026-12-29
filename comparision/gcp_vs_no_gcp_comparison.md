# So Sánh ODM Có GCP vs Không Có GCP

So sánh thực nghiệm chạy tuần tự OpenDroneMap trên **Sheffield Cross Mini** (`36` ảnh DJI FC300S `4000×3000` giống hệt nhau có đầy đủ GPS EXIF). Bản `with_gcp` bổ sung file `gcp_list.txt` (`5` điểm GCP duy nhất hệ UTM Zone 17N, `25` quan sát pixel, `Z = 3.0 m`).

## Tham số thực thi

- **Cờ ODM dùng chung:** `--end-with odm_orthophoto --fast-orthophoto --orthophoto-resolution 5 --max-concurrency 4 --cog`
- **Cờ bổ sung (Có GCP):** `--gcp /datasets/project/gcp_list.txt`
- **Nguồn thống kê:** `opensfm/stats/stats.json` + `benchmark.txt` (`odm_report` không được sinh khi dừng ở `--end-with odm_orthophoto`)
- **Quy ước độ lệch:** `with_gcp − no_gcp` (`+ΔE` hướng Đông, `+ΔN` hướng Bắc)

## Bảng Chỉ Số So Sánh

| Chỉ số | Không GCP (`GPS EXIF`) | Có GCP (`5 GCP`) | Chênh lệch / Ghi chú |
|---|---:|---:|---|
| **Mã thoát (Exit code)** | `0` | `0` | Cả hai hoàn tất không lỗi |
| **Tổng thời gian chạy** | **170.68 s** (2m51s) | **202.90 s** (3m23s) | `+32.22 s` (`+18.9%`) |
| Giai đoạn `opensfm` | 130.22 s | 165.54 s | Bước BA: `25.96 s → 58.29 s` |
| `mvs_texturing` / `odm_orthophoto` | 32.25 s / 3.69 s | 29.21 s / 3.24 s | Gần như tương đương |
| **Số ảnh tái tạo** | 36 / 36 | 36 / 36 | Đều tạo 1 cụm liên thông |
| **Điểm 3D tái tạo** | 37,917 | 37,864 | 180,591 vs 180,846 quan sát |
| **Độ dài track trung bình** | 4.76 | 4.78 | Chất lượng điểm liên kết tương đương |
| **Sai số tái chiếu (px)** | 0.996 | 1.003 | Cả hai đều dưới/xấp xỉ 1 px |
| **GPS RMSE (XY / Z)** | `0.567 m` / `0.220 m`\* | `1.885 m` / **`70.669 m`** | \*Chỉ phản ánh độ khớp nội bộ; lộ sai lệch EXIF |
| **GCP RMSE (X / Y / XY / Z / 3D)** | — | `0.449 / 0.156 / 0.475 / 0.101 / 0.486 m` | `CE90: 0.969 m`, `LE90: 0.175 m` |
| **CRS & GSD ảnh trực giao** | `EPSG:32617`, `5.00 cm/px` | `EPSG:32617`, `5.00 cm/px` | RGBA `uint8` GeoTIFF |
| **Kích thước ảnh (px)** | `3756 × 3047` | `3749 × 3095` | `187.8×152.3 m` vs `187.4×154.7 m` |
| **Dung lượng file (MB)** | 23.90 MB | 23.77 MB | Gần như tương đương |
| **Tâm UTM `(E, N)`** | `(333183.07, 3102938.02)` | `(333185.74, 3102937.37)` | Lệch tâm = `(+2.671, −0.650) m` |

*Lưu ý về sai lệch cao độ Z:* Độ cao EXIF gốc của DJI FC300S trung bình là **`−6.16 m`** (`−6.89` đến `−5.38 m`, mốc tương đối). Khi không có GCP, ODM khớp camera theo mốc 0 tùy ý này; khi neo vào GCP ở `Z = 3.0 m`, độ lệch hệ quy chiếu đứng thực tế khoảng `70.7 m` lập tức lộ rõ.

## Độ Lệch Không Gian Thực Đo (`with_gcp − no_gcp`)

Hai ảnh trực giao được chiếu lại lên cùng lưới UTM Zone 17N độ phân giải `0.25 m/px` (`740×609 px`, diện tích chồng lấp hợp lệ `80.3%`):

| Phương pháp | Khớp / Inliers | ΔE (m) | ΔN (m) | Độ lệch ngang (m) | Tỷ lệ / Góc xoay |
|---|---:|---:|---:|---:|---|
| **Chênh lệch tâm biên ảnh** | — | `+2.671` | `−0.650` | `2.749` | Gồm cả thay đổi khung cắt biên |
| **SIFT + RANSAC (tốt nhất)** | 1,484 / **1,113** (75.0%) | TB `+1.195` (TV `+1.150`) | TB `+0.225` (TV `+0.314`) | **TB `1.423` / TV `1.388`** (`0.11–2.63`) | **`0.98432`** (`−1.57%`), `−0.185°`, RMSE `0.201 m` |
| **ORB + RANSAC** | 2,125 / **1,630** (76.7%) | TB `+0.702` (TV `+0.720`) | TB `+0.359` (TV `+0.432`) | **TB `1.107` / TV `1.118`** (`0.00–2.80`) | **`0.98259`** (`−1.74%`), `−0.276°`, RMSE `0.374 m` |
| **Khớp tâm phương tiện OBB**\* | 22 / (27 vs 23 det.) | TB `+0.984` (TV `+1.020`) | TB `+1.395` (TV `+0.641`) | **TV `1.353`** (TB `2.355`†) | `dronevehicle_yolo11x_obb.pt` |
| **Tương quan pha FFT** | resp. `0.250` | `+0.232` | `−0.013` | `0.232` | Bị suy giảm bởi sai lệch tỷ lệ `−1.57%` |

*\*TB = trung bình (mean), TV = trung vị (median). Ghép cặp tham lam trong bán kính `15 m`; †giá trị trung bình bị kéo lên bởi 1 cặp ngoại lai (`13.891 m`).*

## Ảnh minh chứng Ground Truth & So sánh trực quan

### 1. Ground Truth: 5 điểm khống chế mặt đất (GCP) trên ảnh UAV gốc

![5 điểm khống chế mặt đất Ground Truth trên ảnh UAV gốc](./images/gcp_groundtruth_targets.png)

*Ghi chú:* Tọa độ pixel `(im_x, im_y)` và tọa độ thực địa UTM 17N trích xuất trực tiếp từ `gcp_list.txt` trên ảnh gốc `DJI_0065.JPG` (`4000×3000 px`). Tất cả 5 mốc đều là góc sắc nét (góc sân tennis, sân bóng rổ, mép bê tông) dễ đối chiếu.

### 2. So sánh ảnh trực giao ODM & độ khớp tâm điểm GCP (`8×8 m`)

![So sánh ảnh trực giao và độ khớp tâm điểm GCP](./images/gcp_vs_nogcp_orthophoto_and_gt.png)

*Ghi chú:* Mỗi crop `8×8 m` ở hai hàng dưới được trích theo đúng tọa độ UTM `(E_gt, N_gt)` của từng mốc trên từng file raster. Tâm chữ thập đỏ là vị trí Ground Truth thực tế, vòng vàng nét đứt có bán kính `1.0 m` — hàng **CÓ GCP** bám sát góc mốc hơn rõ rệt so với hàng **KHÔNG GCP**.

### 3. Chồng lớp giả màu Đỏ / Xanh lơ & trường vector dịch chuyển SIFT+RANSAC

![Bản đồ chồng lớp giả màu và trường vector dịch chuyển](./images/gcp_spatial_shift_analysis.png)

*Ghi chú:* Trên ảnh giả màu bên trái, các đường viền tách màu Đỏ/Xanh lơ thể hiện rõ độ lệch ngang giữa hai bản. Bên phải, trường vector SIFT+RANSAC (`1,040 inliers`, `nfeatures=5000`, trung vị `1.411 m`, tỷ lệ `−1.48%` — nhất quán với lần chạy `1,113 inliers` / `1.388 m` trong `gcp_benchmark.json`) cho thấy độ trôi tăng dần từ trung tâm ra rìa phía Tây do sai số tỷ lệ khi thiếu GCP.

## Nhận định thực tế

- **Tác động hình học thực chất:** Ngoài **độ lệch ngang trung vị `~1.1–1.4 m`** (lên tới `2.6–2.8 m` gần rìa khu bay), việc thiếu GCP còn gây **trôi tỷ lệ ngang `~1.6%`** và **sai lệch mốc cao độ đứng `~70.7 m`** — trong khi chi phí chạy thêm GCP chỉ là **`+32 s` (`+18.9%`)**.
- **Khi nào GPS EXIF (không GCP) là đủ:** Trinh sát nhanh, đếm/phân loại đối tượng tương đối, xác định hướng phương tiện, hoặc bản đồ WebGIS đơn thời điểm chấp nhận sai số tuyệt đối `1–3 m` và cao độ chưa hiệu chuẩn.
- **Khi nào bắt buộc dùng GCP (hoặc RTK/PPK):** Phát hiện biến động đa thời gian, chồng lớp bản vẽ CAD/ranh thửa/kỹ thuật, phân tích DSM/thể tích/cao độ, hoặc mọi ứng dụng GIS đòi hỏi độ chính xác tuyệt đối dưới 1 mét và tỷ lệ chuẩn.

Dữ liệu thô: [`gcp_benchmark.json`](./gcp_benchmark.json).

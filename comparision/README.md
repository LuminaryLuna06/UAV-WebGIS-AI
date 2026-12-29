# Các Báo Cáo So Sánh Thực Nghiệm UAV-WebGIS-AI

Hai benchmark thực nghiệm độc lập nhằm đánh giá: (1) toàn bộ 5 mô hình phát hiện đối tượng YOLO và (2) chất lượng định vị địa lý của OpenDroneMap khi không có và có điểm khống chế mặt đất (GCP).

## Báo cáo & Dữ liệu

- **So sánh các mô hình YOLO:** [`yolo_models_comparison.md`](./yolo_models_comparison.md) | [`yolo_benchmark.json`](./yolo_benchmark.json)
- **So sánh ODM có GCP vs không có GCP:** [`gcp_vs_no_gcp_comparison.md`](./gcp_vs_no_gcp_comparison.md) | [`gcp_benchmark.json`](./gcp_benchmark.json)
- **Thư mục ảnh minh chứng & Ground Truth (`images/`):**
  - YOLO: [`yolo_brighton_5models_grid.png`](./images/yolo_brighton_5models_grid.png), [`yolo_aerial234_zoom_comparison.png`](./images/yolo_aerial234_zoom_comparison.png), [`yolo_metrics_chart.png`](./images/yolo_metrics_chart.png)
  - GCP / Ground Truth: [`gcp_groundtruth_targets.png`](./images/gcp_groundtruth_targets.png), [`gcp_vs_nogcp_orthophoto_and_gt.png`](./images/gcp_vs_nogcp_orthophoto_and_gt.png), [`gcp_spatial_shift_analysis.png`](./images/gcp_spatial_shift_analysis.png)

## Tóm tắt điều hành

- **Mô hình YOLO tốt nhất:** `weights/dronevehicle_yolo11x_obb.pt` phù hợp nhất cho bài toán bản đồ hóa phương tiện UAV (mô hình duy nhất xuất khung bao xoay OBB kèm góc hướng `angle_deg`, phát hiện `6` phương tiện trên Brighton Beach / `223` trên Aerial234, không nhiễu lớp ngoài phương tiện). Có thể dùng `weights/visdrone_yolo26s.pt` khi cần tốc độ nhanh gấp `3×` (`40.5 ms/tile`) hoặc tách chi tiết các lớp `car`/`van`/`truck`/`motor` hơn là góc xoay của khung bao.
- **Tác động của GCP lên thời gian & độ chính xác:** Bổ sung 5 điểm GCP hệ UTM 17N (25 quan sát pixel) chỉ làm tăng **`+32.2 s` (`+18.9%`)** thời gian chạy ODM cho 36 ảnh (`170.68 s → 202.90 s`), đạt **GCP RMSE `0.475 m` (XY) / `0.101 m` (Z) / `0.486 m` (3D)**, đồng thời phơi bày **sai lệch hệ quy chiếu độ cao EXIF lên tới `70.67 m`**.
- **Độ lệch không gian thực đo:** Khớp đặc trưng mặt đất (SIFT+RANSAC, `1,113` inliers) ghi nhận **độ lệch ngang trung vị `1.388 m` (trung bình `1.423 m`, tối đa `2.63 m`)** và **trôi tỷ lệ `1.57%`** giữa hai ảnh trực giao không có và có GCP — khẳng định GCP (hoặc RTK/PPK) là thiết yếu cho bài toán chồng lớp đa thời gian và khảo sát trắc địa.
